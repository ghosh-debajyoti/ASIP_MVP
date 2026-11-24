from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.api.dependencies import get_current_user, require_roles
from app.services.search.ai_search_service import AISearchService
from app.services.media.image_management_service import ImageManagementService
from app.schemas.image import CategoriesUpdatePayload, TagsUpdatePayload, ReclassifyPayload
from app.core.exceptions import NotFoundException
from app.models.media import Media

router = APIRouter(prefix="/images", tags=["AI Image Engine"])


@router.get("")
def list_images(
    search: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    search_mode: Optional[str] = Query("keyword"),
    category: Optional[str] = Query(None),
    storage_source: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    media_type: Optional[str] = Query(None),
    favourite_only: bool = Query(False),
    sort_by: Optional[str] = Query("recently_indexed"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Search and list images with Keyword, Visual, or Semantic (NLP Vector) search modes,
    categorical taxonomy filters, storage source filters, and pagination.
    """
    query_text = search or q
    return AISearchService.search_images(
        db=db,
        query=query_text,
        search_mode=search_mode or "keyword",
        category=category,
        storage_source=storage_source,
        date_from=date_from,
        date_to=date_to,
        favourite_only=favourite_only,
        media_type=media_type,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
        user=current_user,
    )


@router.get("/{image_id}")
def get_image_detail(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves full image metadata and classification information."""
    media = db.query(Media).filter(Media.id == image_id).first()
    if not media:
        raise NotFoundException(resource="Image asset", identifier=image_id)
    return AISearchService.serialize_media_response(media, user=current_user)


@router.get("/{image_id}/analysis")
def get_image_analysis(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves deep AI visual analysis details:
    - Concise AI description
    - Detected visual objects
    - Keywords
    - Assigned categories with confidence scores
    - Distinction between AI suggestions and user-confirmed manual changes
    - Vector embedding status
    """
    return ImageManagementService.get_image_analysis(db=db, media_id=image_id, user=current_user)


@router.patch("/{image_id}/categories")
def update_image_categories(
    image_id: str,
    payload: CategoriesUpdatePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Manually modifies the categories assigned to an image.
    Manual changes are marked is_manual=True and are strictly protected against
    silent overwrite by automated classification jobs.
    """
    return ImageManagementService.update_categories(
        db=db,
        media_id=image_id,
        category_names=payload.categories,
        user=current_user,
    )


@router.patch("/{image_id}/tags")
def update_image_tags(
    image_id: str,
    payload: TagsUpdatePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Manually edits the searchable tags for an image.
    Records an audit log entry (tags_modified).
    """
    return ImageManagementService.update_tags(
        db=db,
        media_id=image_id,
        tags=payload.tags,
        user=current_user,
    )


@router.post("/{image_id}/reclassify")
def reclassify_image(
    image_id: str,
    payload: Optional[ReclassifyPayload] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Triggers AI reclassification on an image while preserving any user-confirmed categories.
    Records an activity audit log (image_reclassified).
    """
    return ImageManagementService.reclassify_image(
        db=db,
        media_id=image_id,
        user=current_user,
    )


@router.post("/{image_id}/favourite")
def toggle_image_favourite(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Toggles the favourite status for the authenticated user.
    Records activity log (favourite_added or favourite_removed).
    """
    return ImageManagementService.toggle_favourite(
        db=db,
        media_id=image_id,
        user=current_user,
    )
