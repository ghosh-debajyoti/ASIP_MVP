from typing import Optional, Literal
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.media import (
    MediaCreate,
    MediaUpdate,
    MediaItemResponse,
    MediaListResponse,
    MediaFilterOptionsResponse,
    MediaTagsBreakdownResponse,
    MediaSourceResponse,
    MediaRightsUpdateRequest,
    MediaExternalUseDecisionRequest,
    MediaRightsHistoryResponse,
    ExternalMediaExportResponse,
)
from app.services.media.media_service import MediaService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/media", tags=["Media Discovery Engine"])


@router.get("", response_model=MediaListResponse)
def list_media(
    search: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    media_type: Optional[str] = Query(None),
    species: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    photographer: Optional[str] = Query(None),
    programme: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    usage_rights: Optional[str] = Query(None),
    usage_rights_status: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("recently_indexed"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves searchable media records with combined filtering, pagination,
    and separate verified tags.
    """
    search_term = search or q
    rights_filter = usage_rights or usage_rights_status

    return MediaService.get_media_list(
        db=db,
        search=search_term,
        category=category,
        media_type=media_type,
        species=species,
        location=location,
        date_from=date_from,
        date_to=date_to,
        photographer=photographer,
        programme=programme,
        review_status=review_status,
        usage_rights=rights_filter,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
        user=current_user,
    )


@router.get("/filter-options", response_model=MediaFilterOptionsResponse)
def get_media_filter_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns distinct species, locations, photographers, programmes, and categories
    populated strictly from the authenticated user's accessible indexed media records.
    """
    return MediaService.get_filter_options(db=db, user=current_user)


@router.get("/{media_id}", response_model=MediaItemResponse)
def get_media_detail(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves detailed media information, including tags and available metadata."""
    return MediaService.get_media_by_id(db, media_id, user=current_user)


@router.post("", response_model=MediaItemResponse, status_code=status.HTTP_201_CREATED)
def create_media(
    payload: MediaCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """Creates a new media metadata index entry referencing a Google Drive file."""
    return MediaService.create_media(db, payload.model_dump(), current_user)


@router.patch("/{media_id}", response_model=MediaItemResponse)
def update_media_metadata(
    media_id: str,
    payload: MediaUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """Updates media metadata fields and records an activity audit log."""
    return MediaService.update_media(db, media_id, payload.model_dump(exclude_unset=True), current_user)


@router.delete("/{media_id}")
def delete_media_index(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """
    Removes application index record only.
    Never deletes or alters the original Google Drive file.
    """
    return MediaService.delete_media(db, media_id, current_user)


@router.get("/{media_id}/content")
def get_media_image_content(
    media_id: str,
    variant: Literal["thumbnail", "preview"] = Query("thumbnail"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Streams authenticated image preview/thumbnail bytes for an indexed Google Drive media item.
    Refreshes expired Google Drive `thumbnailLink` CDN URLs server-side without exposing API keys,
    OAuth tokens, or bypassing Firebase/RBAC/per-user access controls.
    """
    image_bytes, content_type = MediaService.fetch_media_image_content(
        db=db,
        media_id=media_id,
        user=current_user,
        variant=variant,
    )
    return Response(
        content=image_bytes,
        media_type=content_type,
        headers={
            "Cache-Control": "private, max-age=1800",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/{media_id}/source", response_model=MediaSourceResponse)
def get_media_original_source(
    media_id: str,
    verify: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns original Google Drive source traceability details and optionally performs
    a read-only accessibility check respecting OAuth / API-key boundaries.
    Never modifies, copies, moves, or exposes tokens for the original file.
    """
    return MediaService.get_media_source(db=db, media_id=media_id, user=current_user, verify=verify)


@router.post("/{media_id}/rights", response_model=MediaItemResponse)
def update_media_rights(
    media_id: str,
    payload: MediaRightsUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """
    Authorized rights verification & status update endpoint.
    Requires Reviewer or Admin role and records a complete audit trail.
    """
    return MediaService.update_media_rights(
        db=db,
        media_id=media_id,
        payload=payload.model_dump(exclude_unset=True),
        user=current_user,
    )


@router.get("/{media_id}/rights/history", response_model=MediaRightsHistoryResponse)
def get_media_rights_history(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves auditable rights-status and external-use history for a media asset."""
    return MediaService.get_rights_history(db=db, media_id=media_id, user=current_user)


@router.post("/{media_id}/external-use", response_model=MediaItemResponse)
def decide_media_external_use(
    media_id: str,
    payload: MediaExternalUseDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """
    Explicit external-use publication approval/revocation endpoint.
    Enforces BOTH verified 'cleared' usage rights AND completed human content review.
    """
    return MediaService.decide_external_use(
        db=db,
        media_id=media_id,
        approved=payload.approved,
        reason=payload.reason,
        user=current_user,
    )


@router.get("/{media_id}/external-export", response_model=ExternalMediaExportResponse)
def export_media_for_external_use(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    External distribution citation/package endpoint.
    Strictly blocked unless usage rights are Cleared, human review is Verified,
    and explicit external-use approval has been granted.
    """
    return MediaService.get_external_export_bundle(db=db, media_id=media_id, user=current_user)


@router.get("/{media_id}/tags", response_model=MediaTagsBreakdownResponse)
def get_media_tags(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves AI-suggested and human-verified tags separately for a media file."""
    return MediaService.get_media_tags_breakdown(db, media_id, user=current_user)
