from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.services.ai.vision_service import VisionAPIService
from app.services.ai.mock_ai_service import MockAIProvider
from app.services.media.media_service import MediaService
from app.core.config import settings
from app.core.exceptions import NotFoundException, ValidationErrorException


class TaggingService:
    @staticmethod
    def get_ai_provider():
        if settings.AI_PROVIDER == "vision":
            return VisionAPIService()
        return MockAIProvider()

    @classmethod
    def trigger_ai_tagging(cls, db: Session, media_id: str, user: User) -> Dict[str, Any]:
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        # Boundary enforcement: Do not send restricted media to external AI services
        if media.usage_rights_status == "restricted":
            raise ValidationErrorException("AI analysis is restricted for this media asset due to usage rights policy.")

        provider = cls.get_ai_provider()
        labels = provider.detect_labels(media.thumbnail_url or media.file_name)

        existing_tag_names = {t.tag_name.lower() for t in media.tags}
        added_labels = []

        for label in labels:
            name = label["name"].strip()
            if name.lower() not in existing_tag_names:
                tag = MediaTag(
                    media_id=media.id,
                    tag_name=name,
                    tag_source="ai",
                    confidence_score=label.get("confidence"),
                    verification_status="pending",  # AI suggestions must always be pending
                )
                db.add(tag)
                added_labels.append(name)
                existing_tag_names.add(name.lower())

        media.review_status = "pending"
        media.updated_at = datetime.now(timezone.utc)

        # Log activity
        log = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="ai_tagging_triggered",
            action_label="Triggered AI Vision labeling",
            entity_type="ai_review",
            entity_id=media.id,
            entity_title=media.file_name,
            details=f"Generated {len(added_labels)} AI suggested tags awaiting human verification: {', '.join(added_labels)}.",
        )
        db.add(log)
        db.commit()
        db.refresh(media)

        return MediaService.serialize_media_item(media)

    @classmethod
    def get_pending_review_media(cls, db: Session) -> List[Dict[str, Any]]:
        # Query items with pending tags or pending review status
        media_with_pending_tags = (
            db.query(MediaTag.media_id)
            .filter(MediaTag.verification_status == "pending")
            .distinct()
            .subquery()
        )

        pending_items = (
            db.query(Media)
            .filter((Media.id.in_(media_with_pending_tags.select())) | (Media.review_status == "pending"))
            .all()
        )

        return [MediaService.serialize_media_item(m) for m in pending_items]

    @classmethod
    def approve_tag(cls, db: Session, media_id: str, tag_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        tag = db.query(MediaTag).filter(MediaTag.id == tag_id, MediaTag.media_id == media_id).first()
        if not tag:
            raise NotFoundException(resource="Tag suggestion", identifier=tag_id)

        media = db.query(Media).filter(Media.id == media_id).first()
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

        return MediaService.serialize_media_item(media)

    @classmethod
    def reject_tag(cls, db: Session, media_id: str, tag_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        tag = db.query(MediaTag).filter(MediaTag.id == tag_id, MediaTag.media_id == media_id).first()
        if not tag:
            raise NotFoundException(resource="Tag suggestion", identifier=tag_id)

        media = db.query(Media).filter(Media.id == media_id).first()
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

        return MediaService.serialize_media_item(media)

    @classmethod
    def add_manual_tag(cls, db: Session, media_id: str, tag_name: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        name = tag_name.strip()
        if not name:
            raise ValidationErrorException("Tag name cannot be empty.")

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

        return MediaService.serialize_media_item(media)

    @classmethod
    def approve_all(cls, db: Session, media_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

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

        return MediaService.serialize_media_item(media)

    @classmethod
    def reject_all(cls, db: Session, media_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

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

        return MediaService.serialize_media_item(media)
