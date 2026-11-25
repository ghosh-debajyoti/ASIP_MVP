import hashlib
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import httpx
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.services.ai.vision_service import VisionAPIService
from app.services.ai.mock_ai_service import MockAIProvider
from app.services.media.media_service import MediaService
from app.core.config import settings
from app.core.exceptions import (
    NotFoundException,
    ValidationErrorException,
    AIProviderConfigurationError,
    AIProviderError,
)


class TaggingService:
    @staticmethod
    def get_ai_provider():
        provider_name = (settings.AI_PROVIDER or "mock").strip().lower()
        if provider_name in ("vision", "gemini"):
            return VisionAPIService()
        if provider_name == "mock":
            return MockAIProvider()
        raise AIProviderConfigurationError(
            f"Unsupported AI_PROVIDER '{settings.AI_PROVIDER}'. Expected 'gemini', 'vision', or 'mock'."
        )

    @staticmethod
    def _resolve_image_bytes(media: Media, provided_bytes: Optional[bytes]) -> bytes:
        if provided_bytes is not None:
            if not provided_bytes:
                raise ValidationErrorException("Uploaded image file is empty.")
            return provided_bytes

        is_mock = (settings.AI_PROVIDER or "mock").strip().lower() == "mock"
        candidate_url = media.preview_url or media.thumbnail_url or media.drive_url
        if candidate_url and candidate_url.startswith(("http://", "https://")) and not is_mock:
            try:
                with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                    resp = client.get(candidate_url)
                if resp.status_code == 200 and resp.content:
                    return resp.content
            except Exception as exc:
                raise ValidationErrorException(
                    f"Unable to fetch image bytes from '{candidate_url}': {exc}"
                )

        if is_mock:
            # Explicit development/test mock mode when no file bytes are uploaded
            return b"mock-dev-image-payload-" + b"\x01\x02\x03\x04\x05\x06\x07\x08" * 16

        raise ValidationErrorException(
            "No image bytes provided and no accessible image URL available for real AI vision analysis."
        )

    @classmethod
    def trigger_ai_tagging(
        cls,
        db: Session,
        media_id: str,
        user: User,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        force: bool = False,
    ) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        MediaService.ensure_media_access(media, user)

        # Boundary enforcement: Do not send restricted media to external AI services
        if media.usage_rights_status == "restricted":
            raise ValidationErrorException("AI analysis is restricted for this media asset due to usage rights policy.")

        # Validate provider configuration before doing any work (never silently fall back to mock)
        provider = cls.get_ai_provider()
        resolved_bytes = cls._resolve_image_bytes(media, image_bytes)
        image_hash = hashlib.sha256(resolved_bytes).hexdigest()

        # Cost & performance: avoid duplicate analysis of unchanged images
        if (
            not force
            and media.ai_image_hash == image_hash
            and media.ai_analysis_status in ("completed", "uncertain")
        ):
            return MediaService.serialize_media_item(media)

        try:
            analysis = provider.analyze_image(
                image_bytes=resolved_bytes,
                mime_type=mime_type or media.mime_type or "image/jpeg",
            )
        except (AIProviderError, AIProviderConfigurationError) as exc:
            media.ai_analysis_status = "failed"
            media.ai_error_message = exc.message
            media.ai_model = getattr(provider, "model_name", None)
            media.updated_at = datetime.now(timezone.utc)
            db.add(
                ActivityLog(
                    user_id=user.id,
                    user_name=user.full_name,
                    user_role=user.role.capitalize(),
                    action="ai_tagging_failed",
                    action_label="AI image analysis failed",
                    entity_type="ai_review",
                    entity_id=media.id,
                    entity_title=media.file_name,
                    details=f"Provider error ({media.ai_model}): {exc.message}",
                )
            )
            db.commit()
            raise

        try:
            now = datetime.now(timezone.utc)
            # Preserve existing tags (especially manual & human-verified tags)
            existing_tag_names = {t.tag_name.lower() for t in media.tags}
            added_labels = []

            for label in analysis.get("labels", []):
                name = label["name"].strip()
                if name and name.lower() not in existing_tag_names:
                    tag = MediaTag(
                        media_id=media.id,
                        tag_name=name,
                        tag_source="ai",
                        tag_category=label.get("category"),
                        confidence_score=label.get("confidence"),
                        verification_status="pending",  # AI suggestions must always be pending
                    )
                    db.add(tag)
                    added_labels.append(name)
                    existing_tag_names.add(name.lower())

            media.ai_analysis_status = "uncertain" if analysis.get("uncertain") else "completed"
            media.ai_model = analysis.get("model_name")
            media.ai_processing_ms = analysis.get("processing_ms")
            media.ai_image_hash = image_hash
            media.ai_analyzed_at = now
            media.ai_error_message = None
            media.ai_categories = analysis.get("categories", [])
            # Store visual inference separately from verified institutional facts
            media.ai_wildlife_metadata = {
                "description": analysis.get("description"),
                "wildlife_metadata": analysis.get("wildlife_metadata"),
                "objects_and_scenes": analysis.get("objects_and_scenes"),
                "visual_characteristics": analysis.get("visual_characteristics"),
                "keywords": analysis.get("keywords"),
                "image_quality": analysis.get("image_quality"),
                "uncertain": analysis.get("uncertain"),
                "uncertainty_reason": analysis.get("uncertainty_reason"),
            }
            media.review_status = "pending"
            media.updated_at = now

            # Log activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="ai_tagging_triggered",
                action_label="Triggered AI Vision analysis",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=(
                    f"Model {media.ai_model} completed in {media.ai_processing_ms}ms "
                    f"(status={media.ai_analysis_status}). Added {len(added_labels)} pending tags."
                ),
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)

    @classmethod
    def get_pending_review_media(
        cls,
        db: Session,
        user: Optional[User] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> List[Dict[str, Any]]:
        # Query items with pending tags or pending review status within user's authorized scope
        media_with_pending_tags = (
            db.query(MediaTag.media_id)
            .filter(MediaTag.verification_status == "pending")
            .distinct()
            .subquery()
        )

        query = (
            db.query(Media)
            .options(selectinload(Media.tags))
            .filter((Media.id.in_(media_with_pending_tags.select())) | (Media.review_status == "pending"))
        )
        query = MediaService.apply_scope_filter(query, user)

        if search and search.strip():
            st = f"%{search.strip().lower()}%"
            query = query.filter(
                or_(
                    Media.file_name.ilike(st),
                    Media.species_common.ilike(st),
                    Media.location.ilike(st),
                )
            )

        offset = (page - 1) * page_size
        pending_items = query.order_by(Media.updated_at.desc()).offset(offset).limit(page_size).all()

        return [MediaService.serialize_media_item(m) for m in pending_items]

    @classmethod
    def approve_tag(cls, db: Session, media_id: str, tag_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        tag = db.query(MediaTag).filter(MediaTag.id == tag_id, MediaTag.media_id == media_id).first()
        if not tag:
            raise NotFoundException(resource="Tag suggestion", identifier=tag_id)

        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        MediaService.ensure_media_access(media, user)

        try:
            reviewer = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            tag.verification_status = "verified"
            tag.reviewed_by = reviewer
            tag.reviewed_at = now

            # Check if any remaining pending tags
            remaining_pending = db.query(MediaTag).filter(
                MediaTag.media_id == media_id,
                MediaTag.id != tag.id,
                MediaTag.verification_status == "pending",
            ).count()

            if remaining_pending == 0:
                media.review_status = "verified"

            media.updated_at = now

            # Log activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="tag_approved",
                action_label="Approved AI suggested tag",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=f"Approved label '{tag.tag_name}' into verified metadata.",
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)

    @classmethod
    def reject_tag(cls, db: Session, media_id: str, tag_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        tag = db.query(MediaTag).filter(MediaTag.id == tag_id, MediaTag.media_id == media_id).first()
        if not tag:
            raise NotFoundException(resource="Tag suggestion", identifier=tag_id)

        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        MediaService.ensure_media_access(media, user)

        try:
            reviewer = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            tag.verification_status = "rejected"
            tag.reviewed_by = reviewer
            tag.reviewed_at = now

            media.updated_at = now

            # Log activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="tag_rejected",
                action_label="Rejected inaccurate AI tag",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=f"Rejected inaccurate AI suggested label '{tag.tag_name}'.",
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)

    @classmethod
    def add_manual_tag(cls, db: Session, media_id: str, tag_name: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        MediaService.ensure_media_access(media, user)

        name = tag_name.strip()
        if not name:
            raise ValidationErrorException("Tag name cannot be empty.")

        try:
            reviewer = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            tag = MediaTag(
                media_id=media.id,
                tag_name=name,
                tag_source="manual",
                verification_status="verified",  # Manually added by staff is verified
                reviewed_by=reviewer,
                reviewed_at=now,
            )
            db.add(tag)

            media.updated_at = now

            # Log activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="tag_manual_added",
                action_label="Added manual verified tag",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=f"Added verified manual tag '{name}'.",
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)

    @classmethod
    def approve_all(cls, db: Session, media_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        MediaService.ensure_media_access(media, user)

        try:
            reviewer = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            pending_tags = db.query(MediaTag).filter(
                MediaTag.media_id == media_id,
                MediaTag.verification_status == "pending",
            ).all()

            tag_names = []
            for t in pending_tags:
                t.verification_status = "verified"
                t.reviewed_by = reviewer
                t.reviewed_at = now
                tag_names.append(t.tag_name)

            media.review_status = "verified"
            media.updated_at = now

            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="tags_reviewed",
                action_label="Bulk approved AI suggested tags",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=f"Bulk approved {len(tag_names)} tags: {', '.join(tag_names)}.",
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)

    @classmethod
    def reject_all(cls, db: Session, media_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        MediaService.ensure_media_access(media, user)

        try:
            reviewer = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            pending_tags = db.query(MediaTag).filter(
                MediaTag.media_id == media_id,
                MediaTag.verification_status == "pending",
            ).all()

            tag_names = []
            for t in pending_tags:
                t.verification_status = "rejected"
                t.reviewed_by = reviewer
                t.reviewed_at = now
                tag_names.append(t.tag_name)

            media.updated_at = now

            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="tags_reviewed",
                action_label="Bulk rejected AI suggested tags",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=f"Bulk rejected {len(tag_names)} tags: {', '.join(tag_names)}.",
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)
