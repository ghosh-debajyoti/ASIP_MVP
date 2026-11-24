from typing import Optional, List
from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.core.config import settings
from app.schemas.drive import (
    DriveSyncStatusResponse,
    DriveConnectionResponse,
    DriveConnectResponse,
    DriveFilesListResponse,
    DriveImportRequest,
    DriveImportResponse,
    BackgroundJobResponse,
    BackgroundJobListResponse,
)
from app.services.drive.drive_indexer import DriveIndexerService
from app.services.drive.multiuser_drive_service import MultiUserDriveService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/drive", tags=["Google Drive Multi-User Integration"])


@router.get("/connect", response_model=DriveConnectResponse)
def connect_drive(
    request: Request,
    redirect_uri: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Initiates Google OAuth 2.0 flow for the currently authenticated user.
    Generates a secure, signed state parameter linked to current user.
    """
    res = MultiUserDriveService.generate_connect_url(user=current_user, redirect_uri=redirect_uri)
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
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
):
    """
    Handles Google OAuth redirect callback:
    - Validates state to ensure user authenticity and prevent CSRF.
    - Exchanges authorization code for credentials.
    - Saves encrypted credentials against the application user.
    - Redirects user back to frontend /drive management page.
    """
    conn = MultiUserDriveService.handle_oauth_callback(db=db, code=code, state=state)

    # Return JSON for automated test suites or API consumers requesting JSON
    accept = request.headers.get("accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return {
            "success": True,
            "connected": True,
            "connection_id": conn.id,
            "google_email": conn.google_email,
            "message": "Google Drive connected successfully.",
        }

    # Browser redirect to frontend Drive connection page
    redirect_url = f"{settings.FRONTEND_URL}/drive?connected=true&email={conn.google_email}"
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
    conn = MultiUserDriveService.get_user_connection(db, current_user)
    configured = MultiUserDriveService.is_oauth_configured()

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates a fresh OAuth authorization URL to reconnect or replace Google account."""
    res = MultiUserDriveService.generate_connect_url(user=current_user, force_prompt=True)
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
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Adds selected Google Drive files to CWS Smart Archive:
    - Creates metadata index records pointing to Drive file IDs.
    - Prevents duplicate imports.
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
    )
    return DriveImportResponse(**res)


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


@router.get("/jobs", response_model=BackgroundJobListResponse)
def list_background_jobs(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lists background processing and sync jobs for the authenticated user."""
    from app.services.queue.job_service import JobService
    jobs = JobService.list_user_jobs(db, current_user, limit=limit)
    return BackgroundJobListResponse(
        jobs=[BackgroundJobResponse(**j) for j in jobs],
        total=len(jobs),
        success=True,
    )


@router.get("/jobs/{job_id}", response_model=BackgroundJobResponse)
def get_background_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves status, progress (0-100%), and metrics for a specific background job."""
    from app.services.queue.job_service import JobService
    from app.core.exceptions import NotFoundException
    status_data = JobService.get_job_status(db, job_id, current_user)
    if not status_data:
        raise NotFoundException(resource="BackgroundJob", identifier=job_id)
    return BackgroundJobResponse(**status_data)


@router.post("/jobs/{job_id}/retry", response_model=BackgroundJobResponse)
def retry_failed_background_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor"])),
):
    """Retries a failed background job with exponential backoff."""
    from app.services.queue.job_service import JobService
    from app.core.exceptions import NotFoundException
    try:
        retried = JobService.retry_failed_job(db, job_id, current_user)
        status_data = JobService.get_job_status(db, retried.id, current_user)
        return BackgroundJobResponse(**status_data)
    except ValueError:
        raise NotFoundException(resource="BackgroundJob", identifier=job_id)
