from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.media import MediaCreate, MediaUpdate, MediaItemResponse, MediaListResponse
from app.schemas.image import CategoriesUpdatePayload, TagsUpdatePayload, ReclassifyPayload
from app.services.media.media_service import MediaService
from app.services.media.image_management_service import ImageManagementService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/media", tags=["Media Discovery Engine"])


@router.get("", response_model=MediaListResponse)
def list_media(
    search: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    search_mode: Optional[str] = Query("keyword"),
    category: Optional[str] = Query(None),
    storage_source: Optional[str] = Query(None),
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
    favourite_only: bool = Query(False),
    sort_by: Optional[str] = Query("recently_indexed"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves searchable media records with combined filtering, pagination,
    multi-modal search modes, and separate verified tags.
    """
    search_term = search or q
    rights_filter = usage_rights or usage_rights_status

    return MediaService.get_media_list(
        db=db,
        search=search_term,
        search_mode=search_mode or "keyword",
        category=category,
        storage_source=storage_source,
        media_type=media_type,
        species=species,
        location=location,
        date_from=date_from,
        date_to=date_to,
        photographer=photographer,
        programme=programme,
        review_status=review_status,
        usage_rights=rights_filter,
        favourite_only=favourite_only,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
        user=current_user,
    )


@router.get("/{media_id}", response_model=MediaItemResponse)
def get_media_detail(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves detailed media information, including tags and available metadata."""
    return MediaService.get_media_by_id(db, media_id, user=current_user)


@router.get("/{media_id}/analysis")
def get_media_analysis(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves deep AI visual classification analysis details."""
    return ImageManagementService.get_image_analysis(db, media_id, current_user)


@router.patch("/{media_id}/categories")
def update_media_categories(
    media_id: str,
    payload: CategoriesUpdatePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Updates categories with manual overwrite protection."""
    return ImageManagementService.update_categories(db, media_id, payload.categories, current_user)


@router.post("/{media_id}/reclassify")
def reclassify_media(
    media_id: str,
    payload: Optional[ReclassifyPayload] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Triggers AI visual reclassification."""
    return ImageManagementService.reclassify_image(db, media_id, current_user)


@router.post("/{media_id}/favourite")
def toggle_media_favourite(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggles favourite status for current user."""
    return ImageManagementService.toggle_favourite(db, media_id, current_user)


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


@router.get("/{media_id}/tags")
def get_media_tags(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves AI-suggested and human-verified tags separately for a media file."""
    return MediaService.get_media_tags_breakdown(db, media_id)


@router.patch("/{media_id}/tags")
def update_media_tags(
    media_id: str,
    payload: TagsUpdatePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Updates image tags manually and logs tags_modified."""
    return ImageManagementService.update_tags(db, media_id, payload.tags, current_user)
