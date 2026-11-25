from typing import Optional, List
from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.media import MediaItemResponse
from app.schemas.ai import TagReviewActionRequest, AddManualTagRequest
from app.services.ai.tagging_service import TaggingService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/ai", tags=["AI Processing & Human Review"])


@router.post("/tag/{media_id}", response_model=MediaItemResponse)
async def trigger_ai_labeling(
    media_id: str,
    force: bool = Query(False),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Submits an authorized media file (or uploaded image bytes) to the AI Vision engine.
    Labels arrive strictly in 'pending' status for subsequent human review.
    """
    image_bytes = await file.read() if file is not None else None
    mime_type = file.content_type if file is not None else None
    return TaggingService.trigger_ai_tagging(
        db=db,
        media_id=media_id,
        user=current_user,
        image_bytes=image_bytes,
        mime_type=mime_type,
        force=force,
    )


@router.get("/reviews", response_model=List[MediaItemResponse])
def get_pending_reviews(
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer", "editor"])),
):
    """Retrieves media records that require staff tag review or verification."""
    return TaggingService.get_pending_review_media(
        db,
        user=current_user,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("/reviews/{media_id}/tags/{tag_id}/approve", response_model=MediaItemResponse)
def approve_media_tag(
    media_id: str,
    tag_id: str,
    payload: Optional[TagReviewActionRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """
    Promotes an AI-suggested tag to verified, searchable metadata.
    Enforces human review by an authorized Reviewer or Admin.
    """
    reviewer_name = payload.reviewer if payload else None
    return TaggingService.approve_tag(db, media_id, tag_id, reviewer_name, current_user)


@router.post("/reviews/{media_id}/tags/{tag_id}/reject", response_model=MediaItemResponse)
def reject_media_tag(
    media_id: str,
    tag_id: str,
    payload: Optional[TagReviewActionRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """Rejects an inaccurate AI-suggested tag."""
    reviewer_name = payload.reviewer if payload else None
    return TaggingService.reject_tag(db, media_id, tag_id, reviewer_name, current_user)


@router.post("/reviews/{media_id}/tags/manual", response_model=MediaItemResponse)
def add_manual_tag(
    media_id: str,
    payload: AddManualTagRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer", "editor"])),
):
    """Allows authorized staff to manually add a verified tag to a media asset."""
    return TaggingService.add_manual_tag(db, media_id, payload.tag_name, payload.reviewer, current_user)


@router.post("/reviews/{media_id}/approve-all", response_model=MediaItemResponse)
def approve_all_media_tags(
    media_id: str,
    payload: Optional[TagReviewActionRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """Bulk approves all pending suggested tags for a media asset."""
    reviewer_name = payload.reviewer if payload else None
    return TaggingService.approve_all(db, media_id, reviewer_name, current_user)


@router.post("/reviews/{media_id}/reject-all", response_model=MediaItemResponse)
def reject_all_media_tags(
    media_id: str,
    payload: Optional[TagReviewActionRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """Bulk rejects all pending suggested tags for a media asset."""
    reviewer_name = payload.reviewer if payload else None
    return TaggingService.reject_all(db, media_id, reviewer_name, current_user)
