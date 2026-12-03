from typing import Optional, List
from urllib.parse import urlencode
from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, status
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import get_db
from app.models.user import User
from app.core.config import settings
from app.schemas.drive import (
    DriveSyncStatusResponse,
    DriveConnectionResponse,
    DriveConnectResponse,
    DriveFilesListResponse,
    DriveFileItem,
    DriveImportRequest,
    DriveImportResponse,
    DriveIntegrationStatusResponse,
    DrivePublicImportRequest,
    DrivePublicFolderIndexRequest,
    DrivePublicFolderIndexResponse,
    DriveSyncJobStatusResponse,
)
from app.services.drive.drive_indexer import DriveIndexerService
from app.services.drive.multiuser_drive_service import MultiUserDriveService, _sanitize_return_to
from app.services.ai.tagging_service import TaggingService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/drive", tags=["Google Drive Multi-User Integration"])


def _is_localhost_url(url: Optional[str]) -> bool:
    cleaned = (url or "").strip().lower()
    return (
        not cleaned
        or "localhost" in cleaned
        or "127.0.0.1" in cleaned
        or "testserver" in cleaned
    )


def _resolve_oauth_redirect_uri(request: Request, explicit_redirect_uri: Optional[str] = None) -> str:
    """
    Resolves the OAuth callback URI:
    - Uses explicitly configured non-localhost GOOGLE_DRIVE_REDIRECT_URI (e.g. Render HTTPS URL).
    - If backend config still points to localhost while serving a remote host (like onrender.com),
      dynamically derives https://<forwarded_host>/api/drive/callback.
    - Rejects untrusted arbitrary redirect_uri overrides in production.
    """
    configured_uri = (settings.GOOGLE_DRIVE_REDIRECT_URI or "").strip()
    if not _is_localhost_url(configured_uri):
        return configured_uri

    forwarded_host = (request.headers.get("x-forwarded-host") or request.url.netloc or "").split(",")[0].strip()
    if forwarded_host and not _is_localhost_url(forwarded_host):
        forwarded_proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "https").split(",")[0].strip()
        if ".onrender.com" in forwarded_host.lower():
            forwarded_proto = "https"
        return f"{forwarded_proto}://{forwarded_host}/api/drive/callback"

    if explicit_redirect_uri and not MultiUserDriveService.is_production_env():
        return explicit_redirect_uri.strip()

    return configured_uri


def _build_frontend_redirect(return_to: str, params: dict) -> str:
    base = (settings.FRONTEND_URL or "http://localhost:3000").strip().rstrip("/")
    safe_path = _sanitize_return_to(return_to)
    return f"{base}{safe_path}?{urlencode(params)}"


@router.get("/connect", response_model=DriveConnectResponse)
def connect_drive(
    request: Request,
    redirect_uri: Optional[str] = Query(None),
    return_to: Optional[str] = Query("/settings"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Initiates Google OAuth 2.0 flow for the currently authenticated user.
    Generates a secure, signed state parameter linked to current user.
    """
    resolved_redirect = _resolve_oauth_redirect_uri(request, redirect_uri)
    res = MultiUserDriveService.generate_connect_url(
        user=current_user,
        redirect_uri=resolved_redirect,
        return_to=_sanitize_return_to(return_to),
    )
    return DriveConnectResponse(
        auth_url=res["auth_url"],
        state=res["state"],
        configured=res["configured"],
        message=res["message"],
        setup_guide=res.get("setup_guide"),
    )


@router.get("/callback")
def drive_oauth_callback(
    request: Request,
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    error_description: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Handles Google OAuth redirect callback:
    - Gracefully handles Google authorization errors (user cancellation, access_denied).
    - Validates state to ensure user authenticity and prevent CSRF.
    - Exchanges authorization code for credentials.
    - Saves encrypted credentials against the application user.
    - Redirects user back to frontend settings or designated return page.
    """
    accept = request.headers.get("accept", "")
    is_json_request = "application/json" in accept and "text/html" not in accept

    if error:
        return_to = "/settings"
        if state:
            try:
                payload = MultiUserDriveService.verify_oauth_state(state)
                return_to = _sanitize_return_to(payload.get("return_to"))
            except Exception:
                pass

        if is_json_request:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "success": False,
                    "connected": False,
                    "error": error,
                    "message": error_description or f"Google Drive connection was not granted: {error}",
                },
            )

        redirect_url = _build_frontend_redirect(return_to, {"drive_error": error})
        return RedirectResponse(url=redirect_url, status_code=status.HTTP_303_SEE_OTHER)

    if not code or not state:
        if is_json_request:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"success": False, "connected": False, "message": "Missing code or state parameter."},
            )
        redirect_url = _build_frontend_redirect("/settings", {"drive_error": "missing_code_or_state"})
        return RedirectResponse(url=redirect_url, status_code=status.HTTP_303_SEE_OTHER)

    try:
        state_payload = MultiUserDriveService.verify_oauth_state(state)
        return_to = _sanitize_return_to(state_payload.get("return_to"))
        conn = MultiUserDriveService.handle_oauth_callback(db=db, code=code, state=state)
    except Exception as e:
        if is_json_request:
            raise e
        err_msg = getattr(e, "message", str(e))
        redirect_url = _build_frontend_redirect("/settings", {"drive_error": err_msg})
        return RedirectResponse(url=redirect_url, status_code=status.HTTP_303_SEE_OTHER)

    # Return JSON for automated test suites or API consumers requesting JSON
    if is_json_request:
        return {
            "success": True,
            "connected": True,
            "connection_id": conn.id,
            "google_email": conn.google_email,
            "message": "Google Drive connected successfully.",
        }

    # Browser redirect to frontend Settings or requested return page
    redirect_url = _build_frontend_redirect(
        return_to,
        {"drive_connected": "true", "email": conn.google_email or ""},
    )
    return RedirectResponse(url=redirect_url, status_code=status.HTTP_303_SEE_OTHER)


@router.get("/connection", response_model=DriveConnectionResponse)
def get_current_drive_connection(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves the currently connected Google Drive account for the authenticated user.
    Never exposes encrypted or decrypted OAuth credentials.
    """
    conn = MultiUserDriveService.get_user_connection(db, current_user, include_expired=True)
    configured = MultiUserDriveService.is_oauth_configured()

    if conn and conn.connection_status == "active" and MultiUserDriveService.is_production_env() and configured:
        from app.core.encryption import decrypt_token

        has_decryptable_token = bool(
            decrypt_token(conn.encrypted_access_token) or decrypt_token(conn.encrypted_refresh_token)
        )
        if not has_decryptable_token:
            conn.connection_status = "expired"
            db.commit()
            db.refresh(conn)

    if not conn:
        return DriveConnectionResponse(
            connected=False,
            connection_status="disconnected",
            configured=configured,
            setup_guide=MultiUserDriveService.get_setup_guide() if not configured else None,
            app_user_id=current_user.id,
            user_name=current_user.full_name,
        )

    return DriveConnectionResponse(
        connected=(conn.connection_status == "active"),
        connection_id=conn.id,
        google_user_id=conn.google_user_id,
        google_email=conn.google_email,
        profile_picture=conn.profile_picture,
        connection_status=conn.connection_status,
        connected_at=conn.connected_at.isoformat() if conn.connected_at else None,
        last_synced_at=conn.last_synced_at.isoformat() if conn.last_synced_at else None,
        is_cws_shared=conn.is_cws_shared,
        configured=configured,
        app_user_id=current_user.id,
        user_name=current_user.full_name,
    )


@router.post("/reconnect", response_model=DriveConnectResponse)
def reconnect_drive(
    request: Request,
    return_to: Optional[str] = Query("/settings"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates a fresh OAuth authorization URL to reconnect or replace Google account."""
    resolved_redirect = _resolve_oauth_redirect_uri(request)
    res = MultiUserDriveService.generate_connect_url(
        user=current_user,
        redirect_uri=resolved_redirect,
        force_prompt=True,
        return_to=_sanitize_return_to(return_to),
    )
    return DriveConnectResponse(
        auth_url=res["auth_url"],
        state=res["state"],
        configured=res["configured"],
        message="Generated reconnection authorization URL.",
        setup_guide=res.get("setup_guide"),
    )


@router.delete("/disconnect")
def disconnect_drive(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Disconnects the user's Google account.
    Non-destructive: Does NOT delete original Google Drive files or indexed media records.
    """
    success = MultiUserDriveService.disconnect_connection(db, current_user)
    return {
        "success": True,
        "disconnected": success,
        "message": "Google Drive disconnected. Original files and archive records were preserved.",
    }


@router.get("/files", response_model=DriveFilesListResponse)
def list_drive_files(
    folder_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    mime_type: Optional[str] = Query(None, alias="mime_filter"),
    page_size: int = Query(50, ge=1, le=100),
    page_token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Lists files and folders accessible by the user's connected Google account.
    Marks items that are already imported into the CWS Smart Archive.
    """
    res = MultiUserDriveService.list_files(
        db=db,
        user=current_user,
        folder_id=folder_id,
        search=search,
        mime_filter=mime_type,
        page_size=page_size,
        page_token=page_token,
    )
    return DriveFilesListResponse(
        files=res.get("files", []),
        next_page_token=res.get("next_page_token"),
        current_folder=res.get("current_folder"),
        breadcrumbs=res.get("breadcrumbs", []),
        total_count=res.get("total_count", 0),
        success=True,
    )


@router.get("/folders/{folder_id}", response_model=DriveFilesListResponse)
def get_folder_contents(
    folder_id: str,
    search: Optional[str] = Query(None),
    mime_type: Optional[str] = Query(None, alias="mime_filter"),
    page_size: int = Query(50, ge=1, le=100),
    page_token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Navigates into a subfolder of the user's connected Google Drive."""
    res = MultiUserDriveService.list_files(
        db=db,
        user=current_user,
        folder_id=folder_id,
        search=search,
        mime_filter=mime_type,
        page_size=page_size,
        page_token=page_token,
    )
    return DriveFilesListResponse(
        files=res.get("files", []),
        next_page_token=res.get("next_page_token"),
        current_folder=res.get("current_folder"),
        breadcrumbs=res.get("breadcrumbs", []),
        total_count=res.get("total_count", 0),
        success=True,
    )


@router.post("/import", response_model=DriveImportResponse)
def import_selected_files(
    payload: DriveImportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Adds selected Google Drive files to CWS Smart Archive:
    - Creates metadata index records pointing to Drive file IDs.
    - Prevents duplicate imports.
    - Optionally queues Google Cloud Vision analysis for newly imported images.
    - Never copies, moves, renames, or deletes original files.
    """
    res = MultiUserDriveService.import_selected_files(
        db=db,
        user=current_user,
        file_ids=payload.file_ids,
        share_to_cws=payload.share_to_cws,
        photographer=payload.photographer,
        location=payload.location,
        programme=payload.programme,
        run_cloud_vision=payload.run_cloud_vision,
    )
    if (
        payload.run_cloud_vision
        and (settings.CLOUD_VISION_ENABLED or TaggingService.is_gemini_configured())
        and res.get("imported_items")
    ):
        bound_factory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind())
        for item in res["imported_items"]:
            if item.get("media_type") == "image":
                background_tasks.add_task(
                    TaggingService.run_cloud_vision_background_task,
                    media_id=item["id"],
                    user_id=current_user.id,
                    session_factory=bound_factory,
                )
    return DriveImportResponse(**res)


@router.post("/folders/{folder_id}/index", response_model=DrivePublicFolderIndexResponse)
def index_user_drive_folder(
    folder_id: str,
    background_tasks: BackgroundTasks,
    payload: Optional[DrivePublicFolderIndexRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Queues background indexing + optional Cloud Vision analysis for a folder
    (or 'root') in the authenticated user's connected Google Drive.
    """
    req = payload or DrivePublicFolderIndexRequest()
    job_info = MultiUserDriveService.start_user_folder_index_job(
        db=db,
        user=current_user,
        folder_id=folder_id,
    )
    bound_factory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind())
    background_tasks.add_task(
        MultiUserDriveService.run_user_folder_index_background,
        job_id=job_info["job_id"],
        folder_id=job_info["folder_id"],
        user_id=current_user.id,
        share_to_cws=req.share_to_cws,
        run_cloud_vision=req.run_cloud_vision,
        photographer=req.photographer,
        location=req.location,
        programme=req.programme,
        session_factory=bound_factory,
    )
    return DrivePublicFolderIndexResponse(**job_info)


@router.get("/sync-jobs/{job_id}", response_model=DriveSyncJobStatusResponse)
def get_drive_sync_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves SyncLog progress for a connected or public Google Drive indexing job."""
    return MultiUserDriveService.get_sync_job_status(db=db, job_id=job_id)


@router.get("/sync-history")
def get_sync_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves recent Google Drive synchronization activity logs."""
    history = MultiUserDriveService.get_sync_history(db, current_user)
    return {
        "success": True,
        "items": history,
        "total": len(history),
    }


# Backward-compatible endpoints
@router.get("/sync-status", response_model=DriveSyncStatusResponse)
def get_drive_sync_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves overall connection status and latest Google Drive metrics."""
    return DriveIndexerService.get_sync_status(db)


@router.post("/sync", response_model=DriveSyncStatusResponse)
def trigger_drive_synchronisation(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor"])),
):
    """
    Triggers manual Google Drive synchronisation.
    Discovers newly added media files without modifying original Drive files.
    """
    return DriveIndexerService.perform_sync(db, current_user, sync_type="manual")


@router.get("/status", response_model=DriveIntegrationStatusResponse)
def get_drive_integration_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns authentic Google Drive API v3 configuration and user connection status.
    Never exposes backend API keys or OAuth credentials.
    """
    return MultiUserDriveService.get_integration_status(db=db, user=current_user)


@router.get("/public/folders/{folder_id}", response_model=DriveFilesListResponse)
def browse_public_drive_folder(
    folder_id: str,
    search: Optional[str] = Query(None),
    mime_filter: Optional[str] = Query("image"),
    page_size: int = Query(50, ge=1, le=100),
    page_token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Lists publicly accessible files and subfolders in a Google Drive folder using the backend API key.
    Private folders require Google OAuth 2.0 and will return 403/404 from Google Drive.
    """
    res = MultiUserDriveService.list_public_folder(
        db=db,
        user=current_user,
        folder_id=folder_id,
        search=search,
        mime_filter=mime_filter,
        page_size=page_size,
        page_token=page_token,
    )
    return DriveFilesListResponse(
        files=res.get("files", []),
        next_page_token=res.get("next_page_token"),
        current_folder=res.get("current_folder"),
        breadcrumbs=res.get("breadcrumbs", []),
        total_count=res.get("total_count", 0),
        success=True,
    )


@router.get("/public/files/{file_id}", response_model=DriveFileItem)
def get_public_drive_file(
    file_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieves metadata for a publicly accessible Google Drive file via API v3."""
    return MultiUserDriveService.get_public_file_metadata(user=current_user, file_id=file_id)


@router.post("/public/import", response_model=DriveImportResponse)
def import_public_drive_files(
    payload: DrivePublicImportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Imports selected publicly accessible Google Drive image files into CWS Smart Archive:
    - Validates image MIME types, file sizes, and duplicates.
    - Never modifies or deletes original Google Drive files.
    - Leaves AI analysis status as 'not_analyzed' unless run_cloud_vision=True queues background analysis.
    """
    res = MultiUserDriveService.import_public_files(
        db=db,
        user=current_user,
        file_ids=payload.file_ids,
        share_to_cws=payload.share_to_cws,
        photographer=payload.photographer,
        location=payload.location,
        programme=payload.programme,
    )
    if (
        payload.run_cloud_vision
        and (settings.CLOUD_VISION_ENABLED or TaggingService.is_gemini_configured())
        and res.get("imported_items")
    ):
        bound_factory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind())
        for item in res["imported_items"]:
            background_tasks.add_task(
                TaggingService.run_cloud_vision_background_task,
                media_id=item["id"],
                user_id=current_user.id,
                session_factory=bound_factory,
            )
    return DriveImportResponse(**res)


@router.post("/public/folders/{folder_id}/index", response_model=DrivePublicFolderIndexResponse)
def index_public_drive_folder(
    folder_id: str,
    background_tasks: BackgroundTasks,
    payload: Optional[DrivePublicFolderIndexRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Queues in-process background indexing for a publicly accessible Google Drive folder.
    Persists job progress in SyncLog; note that FastAPI BackgroundTasks does not survive server restarts.
    """
    req = payload or DrivePublicFolderIndexRequest()
    job_info = MultiUserDriveService.start_public_folder_index_job(
        db=db,
        user=current_user,
        folder_id=folder_id,
    )
    bound_factory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind())
    background_tasks.add_task(
        MultiUserDriveService.run_public_folder_index_background,
        job_id=job_info["job_id"],
        folder_id=job_info["folder_id"],
        user_id=current_user.id,
        share_to_cws=req.share_to_cws,
        run_cloud_vision=req.run_cloud_vision,
        photographer=req.photographer,
        location=req.location,
        programme=req.programme,
        session_factory=bound_factory,
    )
    return DrivePublicFolderIndexResponse(**job_info)


@router.get("/public/sync-jobs/{job_id}", response_model=DriveSyncJobStatusResponse)
def get_public_sync_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves SyncLog progress for a public Google Drive indexing job."""
    return MultiUserDriveService.get_sync_job_status(db=db, job_id=job_id)
