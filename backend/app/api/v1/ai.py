from typing import Optional, List
from fastapi import APIRouter, Depends, Body, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.media import MediaItemResponse
from app.schemas.ai import TagReviewActionRequest, AddManualTagRequest
from app.services.ai.tagging_service import TaggingService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/ai", tags=["AI Processing & Human Review"])


@router.post("/tag/{media_id}", response_model=MediaItemResponse)
def trigger_ai_labeling(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Submits an authorized media file to the AI Vision labeling engine.
    Labels arrive strictly in 'pending' status for subsequent human review.
    """
    return TaggingService.trigger_ai_tagging(db, media_id, current_user)


@router.get("/reviews", response_model=List[MediaItemResponse])
def get_pending_reviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves media records that require staff tag review or verification."""
    return TaggingService.get_pending_review_media(db)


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
