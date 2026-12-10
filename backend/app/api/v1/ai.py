from typing import Optional, List, Union
from fastapi import APIRouter, BackgroundTasks, Depends, Query, UploadFile, File
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.media import Media
from app.models.user import User
from app.schemas.media import MediaItemResponse
from app.schemas.ai import (
    TagReviewActionRequest,
    AddManualTagRequest,
    CloudVisionStatusResponse,
    CloudVisionBackgroundQueuedResponse,
)
from app.services.ai.tagging_service import TaggingService
from app.services.media.media_service import MediaService
from app.core.exceptions import NotFoundException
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


@router.get("/cloud-vision/status", response_model=CloudVisionStatusResponse)
def get_cloud_vision_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns Google Cloud Vision API v1 configuration readiness, feature toggles,
    and current monthly usage/budget status without ever exposing the API key.
    """
    return TaggingService.get_cloud_vision_usage(db)


def _prepare_ai_background_job(db: Session, media_id: str, user: User) -> None:
    """Validates access and rights policy before setting status='processing' for background AI jobs."""
    from app.core.exceptions import ValidationErrorException

    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        raise NotFoundException(resource="Media item", identifier=media_id)
    MediaService.ensure_media_access(media, user)
    if media.usage_rights_status == "restricted":
        raise ValidationErrorException("AI analysis is restricted for this media asset due to usage rights policy.")
    media.ai_analysis_status = "processing"
    media.ai_error_message = None
    db.commit()


@router.post(
    "/analyze/{media_id}",
    response_model=Union[MediaItemResponse, CloudVisionBackgroundQueuedResponse],
)
async def analyze_media_auto(
    media_id: str,
    background_tasks: BackgroundTasks,
    background: bool = Query(False),
    force: bool = Query(False),
    enable_labels: Optional[bool] = Query(None),
    enable_objects: Optional[bool] = Query(None),
    enable_properties: Optional[bool] = Query(None),
    enable_ocr: Optional[bool] = Query(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Runs AI image analysis using the active backend configuration:
    - Uses Gemini multimodal when AI_PROVIDER=gemini/vision, OR
    - Uses Cloud Vision API v1 with automatic fallback to Gemini if configured.
    """
    image_bytes = await file.read() if file is not None else None
    mime_type = file.content_type if file is not None else None

    if background:
        _prepare_ai_background_job(db, media_id, current_user)

        session_factory = db.get_bind()
        from sqlalchemy.orm import sessionmaker

        bound_factory = sessionmaker(autocommit=False, autoflush=False, bind=session_factory)
        background_tasks.add_task(
            TaggingService.run_preferred_ai_background_task,
            media_id=media_id,
            user_id=current_user.id,
            image_bytes=image_bytes,
            mime_type=mime_type,
            force=force,
            enable_labels=enable_labels,
            enable_objects=enable_objects,
            enable_properties=enable_properties,
            enable_ocr=enable_ocr,
            session_factory=bound_factory,
        )
        return CloudVisionBackgroundQueuedResponse(
            queued=True,
            media_id=media_id,
            status="processing",
            message="AI image analysis queued for background processing.",
        )

    return TaggingService.trigger_preferred_ai_analysis(
        db=db,
        media_id=media_id,
        user=current_user,
        image_bytes=image_bytes,
        mime_type=mime_type,
        force=force,
        enable_labels=enable_labels,
        enable_objects=enable_objects,
        enable_properties=enable_properties,
        enable_ocr=enable_ocr,
    )


@router.post(
    "/cloud-vision/analyze/{media_id}",
    response_model=Union[MediaItemResponse, CloudVisionBackgroundQueuedResponse],
)
async def analyze_with_cloud_vision(
    media_id: str,
    background_tasks: BackgroundTasks,
    background: bool = Query(False),
    force: bool = Query(False),
    enable_labels: Optional[bool] = Query(None),
    enable_objects: Optional[bool] = Query(None),
    enable_properties: Optional[bool] = Query(None),
    enable_ocr: Optional[bool] = Query(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Analyzes an image using official Google Cloud Vision API v1 (Label Detection,
    Object Localization, Image Properties, OCR). Accepts uploaded image bytes or
    retrieves accessible Google Drive content securely via Drive API v3.
    """
    image_bytes = await file.read() if file is not None else None
    mime_type = file.content_type if file is not None else None

    if background:
        _prepare_ai_background_job(db, media_id, current_user)

        session_factory = db.get_bind()
        from sqlalchemy.orm import sessionmaker

        bound_factory = sessionmaker(autocommit=False, autoflush=False, bind=session_factory)
        background_tasks.add_task(
            TaggingService.run_cloud_vision_background_task,
            media_id=media_id,
            user_id=current_user.id,
            image_bytes=image_bytes,
            mime_type=mime_type,
            force=force,
            enable_labels=enable_labels,
            enable_objects=enable_objects,
            enable_properties=enable_properties,
            enable_ocr=enable_ocr,
            session_factory=bound_factory,
        )
        return CloudVisionBackgroundQueuedResponse(
            queued=True,
            media_id=media_id,
            status="processing",
            message="Google Cloud Vision analysis queued for background processing.",
        )

    return TaggingService.trigger_cloud_vision_analysis(
        db=db,
        media_id=media_id,
        user=current_user,
        image_bytes=image_bytes,
        mime_type=mime_type,
        force=force,
        enable_labels=enable_labels,
        enable_objects=enable_objects,
        enable_properties=enable_properties,
        enable_ocr=enable_ocr,
    )
