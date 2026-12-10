import hashlib
import logging
import re
import threading
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timezone
import httpx
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.activity_log import ActivityLog
from app.models.drive_connection import DriveConnection
from app.models.user import User
from app.database.session import SessionLocal
from app.services.ai.vision_service import VisionAPIService, CloudVisionService
from app.services.ai.mock_ai_service import MockAIProvider
from app.services.drive.real_drive_adapter import RealGoogleDriveAdapter, is_valid_api_key_value
from app.core.encryption import decrypt_token
from app.services.media.media_service import MediaService
from app.core.config import settings
from app.core.exceptions import (
    CWSException,
    NotFoundException,
    ValidationErrorException,
    AIProviderConfigurationError,
    AIProviderError,
)

logger = logging.getLogger("cws.ai.tagging")
_CLOUD_VISION_BUDGET_LOCK = threading.Lock()


class TaggingService:
    @staticmethod
    def is_gemini_configured() -> bool:
        raw = (settings.GEMINI_API_KEY or "").strip()
        return bool(raw and len(raw) >= 16 and "YOUR_" not in raw)

    @staticmethod
    def is_cloud_vision_configured() -> bool:
        raw = (settings.GOOGLE_CLOUD_VISION_API_KEY or "").strip()
        return bool(settings.CLOUD_VISION_ENABLED and raw and len(raw) >= 16 and "YOUR_" not in raw)

    @staticmethod
    def get_ai_provider():
        provider_name = (settings.AI_PROVIDER or "mock").strip().lower()
        if provider_name in ("vision", "gemini"):
            return VisionAPIService()
        if provider_name == "cloud_vision":
            return CloudVisionService()
        if provider_name == "mock":
            return MockAIProvider()
        raise AIProviderConfigurationError(
            f"Unsupported AI_PROVIDER '{settings.AI_PROVIDER}'. Expected 'gemini', 'vision', 'cloud_vision', or 'mock'."
        )

    @staticmethod
    def _resolve_drive_image_bytes(media: Media, db: Optional[Session] = None) -> Optional[bytes]:
        """Retrieves accessible image bytes via official Google Drive API v3 (OAuth or API key)."""
        if not media.drive_file_id:
            return None

        if media.drive_connection_id and db is not None:
            conn = (
                db.query(DriveConnection)
                .filter(
                    DriveConnection.id == media.drive_connection_id,
                    DriveConnection.connection_status == "active",
                )
                .first()
            )
            if conn:
                from app.services.drive.multiuser_drive_service import MultiUserDriveService

                MultiUserDriveService.refresh_connection_tokens(db, conn)
                raw_access = decrypt_token(conn.encrypted_access_token)
                raw_refresh = decrypt_token(conn.encrypted_refresh_token)
                if raw_access and not raw_access.startswith("mock-"):
                    adapter = RealGoogleDriveAdapter(
                        access_token=raw_access,
                        refresh_token=raw_refresh,
                        token_expiry=conn.token_expiry,
                    )
                    if adapter.is_connected():
                        return adapter.download_file_bytes(media.drive_file_id)["bytes"]

        if is_valid_api_key_value(settings.GOOGLE_DRIVE_API_KEY):
            adapter = RealGoogleDriveAdapter(api_key=settings.GOOGLE_DRIVE_API_KEY)
            if adapter.is_connected():
                return adapter.download_file_bytes(media.drive_file_id)["bytes"]

        return None

    @staticmethod
    def _resolve_image_bytes(
        media: Media,
        provided_bytes: Optional[bytes],
        db: Optional[Session] = None,
        allow_drive_api: bool = False,
    ) -> bytes:
        if provided_bytes is not None:
            if not provided_bytes:
                raise ValidationErrorException("Uploaded image file is empty.")
            return provided_bytes

        if allow_drive_api and media.drive_file_id:
            drive_bytes = TaggingService._resolve_drive_image_bytes(media, db=db)
            if drive_bytes:
                return drive_bytes

        is_mock = (settings.AI_PROVIDER or "mock").strip().lower() == "mock" and not allow_drive_api
        candidate_url = media.preview_url or media.thumbnail_url or media.drive_url
        if (
            candidate_url
            and candidate_url.startswith(("http://", "https://"))
            and "drive.google.com/file/" not in candidate_url
            and not is_mock
        ):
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
            "No image bytes provided and the Google Drive file could not be retrieved securely. "
            "Upload the image directly or ensure the Drive file is accessible."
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
        provider_override: Optional[Any] = None,
    ) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        MediaService.ensure_media_access(media, user)

        # Boundary enforcement: Do not send restricted media to external AI services
        if media.usage_rights_status == "restricted":
            raise ValidationErrorException("AI analysis is restricted for this media asset due to usage rights policy.")

        # Validate provider configuration before doing any work (never silently fall back to mock)
        provider = provider_override if provider_override is not None else cls.get_ai_provider()
        allow_drive = not isinstance(provider, MockAIProvider)
        resolved_bytes = cls._resolve_image_bytes(
            media,
            image_bytes,
            db=db,
            allow_drive_api=allow_drive,
        )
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
            media.external_use_status = "not_approved"
            media.external_use_approved_by = None
            media.external_use_approved_at = None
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

    @staticmethod
    def get_cloud_vision_usage(db: Session) -> Dict[str, Any]:
        """Tracks monthly Google Cloud Vision API v1 usage and free-tier budget cleanly."""
        now = datetime.now(timezone.utc)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        logs = (
            db.query(ActivityLog)
            .filter(
                ActivityLog.action == "cloud_vision_api_call",
                ActivityLog.created_at >= month_start,
            )
            .all()
        )
        units_used = 0
        for row in logs:
            match = re.search(r"units=(\d+)", row.details or "")
            units_used += int(match.group(1)) if match else 1

        raw_key = (settings.GOOGLE_CLOUD_VISION_API_KEY or "").strip()
        key_configured = bool(raw_key and len(raw_key) >= 16 and "YOUR_" not in raw_key)
        limit = max(0, int(settings.CLOUD_VISION_MONTHLY_REQUEST_LIMIT))

        return {
            "enabled": bool(settings.CLOUD_VISION_ENABLED),
            "api_key_configured": key_configured,
            "features": {
                "labels": bool(settings.CLOUD_VISION_ENABLE_LABELS),
                "objects": bool(settings.CLOUD_VISION_ENABLE_OBJECTS),
                "image_properties": bool(settings.CLOUD_VISION_ENABLE_PROPERTIES),
                "ocr": bool(settings.CLOUD_VISION_ENABLE_OCR),
            },
            "monthly_requests_used": len(logs),
            "monthly_feature_units_used": units_used,
            "monthly_request_limit": limit,
            "remaining_budget": max(0, limit - units_used),
            "month": now.strftime("%Y-%m"),
            "ai_provider": (settings.AI_PROVIDER or "mock").strip().lower(),
            "ai_model": settings.AI_MODEL,
            "gemini_configured": TaggingService.is_gemini_configured(),
            "success": True,
        }

    @classmethod
    def _reserve_cloud_vision_budget(
        cls,
        db: Session,
        user: User,
        media: Media,
        requested_units: int,
        features_used: List[str],
    ) -> ActivityLog:
        """
        Atomically checks and reserves Cloud Vision monthly budget units under a process lock
        so concurrent requests cannot exceed CLOUD_VISION_MONTHLY_REQUEST_LIMIT.
        """
        with _CLOUD_VISION_BUDGET_LOCK:
            usage = cls.get_cloud_vision_usage(db)
            if usage["monthly_feature_units_used"] + requested_units > usage["monthly_request_limit"]:
                raise CWSException(
                    status_code=429,
                    message=(
                        "Monthly Google Cloud Vision free-tier budget reached "
                        f"({usage['monthly_feature_units_used']}/{usage['monthly_request_limit']} units used). "
                        "Automatic paid escalation is disabled."
                    ),
                    error_code="CLOUD_VISION_MONTHLY_LIMIT_REACHED",
                )
            reservation = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="cloud_vision_api_call",
                action_label="Ran Google Cloud Vision v1 analysis",
                entity_type="ai_review",
                entity_id=media.id,
                entity_title=media.file_name,
                details=(
                    f"units={requested_units} status=reserved features={','.join(features_used)}"
                ),
            )
            db.add(reservation)
            db.commit()
            db.refresh(reservation)
            return reservation

    @classmethod
    def trigger_cloud_vision_analysis(
        cls,
        db: Session,
        media_id: str,
        user: User,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        force: bool = False,
        enable_labels: Optional[bool] = None,
        enable_objects: Optional[bool] = None,
        enable_properties: Optional[bool] = None,
        enable_ocr: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Runs Google Cloud Vision API v1 analysis on uploaded or Drive-retrieved image bytes:
        - Enforces usage-rights restrictions, monthly budget limits, and duplicate hash skip.
        - Stores labels/objects strictly as 'pending' MediaTag records (never auto-confirms species).
        - Stores bounding boxes, dominant colors, and OCR text in ai_wildlife_metadata['cloud_vision'].
        """
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media item", identifier=media_id)

        MediaService.ensure_media_access(media, user)

        if media.usage_rights_status == "restricted":
            raise ValidationErrorException("AI analysis is restricted for this media asset due to usage rights policy.")

        provider = CloudVisionService()
        features = provider.resolve_requested_features(
            enable_labels=enable_labels,
            enable_objects=enable_objects,
            enable_properties=enable_properties,
            enable_ocr=enable_ocr,
        )
        features_used = [f["type"] for f in features]

        # Avoid unnecessary Drive downloads or repeat Cloud Vision calls when already analyzed
        if (
            not force
            and image_bytes is None
            and media.ai_model == CloudVisionService.MODEL_NAME
            and media.ai_analysis_status in ("completed", "uncertain")
        ):
            return MediaService.serialize_media_item(media)

        try:
            resolved_bytes = cls._resolve_image_bytes(
                media,
                image_bytes,
                db=db,
                allow_drive_api=True,
            )
        except CWSException as exc:
            media.ai_analysis_status = "failed"
            media.ai_error_message = exc.message
            media.ai_model = CloudVisionService.MODEL_NAME
            media.updated_at = datetime.now(timezone.utc)
            db.commit()
            raise

        sig = ",".join(sorted(features_used)).encode("utf-8")
        image_hash = hashlib.sha256(resolved_bytes + b"::" + sig).hexdigest()

        if (
            not force
            and media.ai_image_hash == image_hash
            and media.ai_model == CloudVisionService.MODEL_NAME
            and media.ai_analysis_status in ("completed", "uncertain")
        ):
            return MediaService.serialize_media_item(media)

        reservation = cls._reserve_cloud_vision_budget(
            db=db,
            user=user,
            media=media,
            requested_units=len(features),
            features_used=features_used,
        )

        try:
            analysis = provider.analyze_image(
                image_bytes=resolved_bytes,
                mime_type=mime_type or media.mime_type or "image/jpeg",
                context={
                    "enable_labels": enable_labels,
                    "enable_objects": enable_objects,
                    "enable_properties": enable_properties,
                    "enable_ocr": enable_ocr,
                },
            )
        except (AIProviderError, AIProviderConfigurationError, CWSException) as exc:
            # Release reserved units whenever Google rejected/aborted the request without processing
            if isinstance(exc, AIProviderConfigurationError) or getattr(exc, "status_code", 500) in (
                400,
                401,
                403,
                502,
                503,
                504,
            ):
                reservation.details = f"units=0 status=aborted features={','.join(features_used)}"
            else:
                reservation.details = f"units={len(features)} status=failed features={','.join(features_used)}"
            media.ai_analysis_status = "failed"
            media.ai_error_message = exc.message
            media.ai_model = CloudVisionService.MODEL_NAME
            media.updated_at = datetime.now(timezone.utc)
            db.add(
                ActivityLog(
                    user_id=user.id,
                    user_name=user.full_name,
                    user_role=user.role.capitalize(),
                    action="ai_tagging_failed",
                    action_label="Cloud Vision image analysis failed",
                    entity_type="ai_review",
                    entity_id=media.id,
                    entity_title=media.file_name,
                    details=f"Cloud Vision error: {exc.message}",
                )
            )
            db.commit()
            raise

        try:
            now = datetime.now(timezone.utc)
            existing_tag_names = {t.tag_name.lower() for t in media.tags}
            added_labels = []

            for label in analysis.get("labels", []):
                name = label["name"].strip()
                if name and name.lower() not in existing_tag_names:
                    db.add(
                        MediaTag(
                            media_id=media.id,
                            tag_name=name,
                            tag_source="ai",
                            tag_category=label.get("category"),
                            confidence_score=label.get("confidence"),
                            verification_status="pending",
                        )
                    )
                    added_labels.append(name)
                    existing_tag_names.add(name.lower())

            media.ai_analysis_status = "uncertain" if analysis.get("uncertain") else "completed"
            media.ai_model = analysis.get("model_name")
            media.ai_processing_ms = analysis.get("processing_ms")
            media.ai_image_hash = image_hash
            media.ai_analyzed_at = now
            media.ai_error_message = None

            existing_meta = dict(media.ai_wildlife_metadata) if isinstance(media.ai_wildlife_metadata, dict) else {}
            existing_meta.update(
                {
                    "description": analysis.get("description"),
                    "wildlife_metadata": analysis.get("wildlife_metadata"),
                    "objects_and_scenes": analysis.get("objects_and_scenes"),
                    "visual_characteristics": analysis.get("visual_characteristics"),
                    "keywords": analysis.get("keywords"),
                    "image_quality": analysis.get("image_quality"),
                    "uncertain": analysis.get("uncertain"),
                    "uncertainty_reason": analysis.get("uncertainty_reason"),
                    "cloud_vision": analysis.get("cloud_vision"),
                }
            )
            media.ai_wildlife_metadata = existing_meta
            media.review_status = "pending"
            media.external_use_status = "not_approved"
            media.external_use_approved_by = None
            media.external_use_approved_at = None
            media.updated_at = now

            # Update persistent monthly API usage record
            reservation.details = (
                f"units={len(features)} status=completed features={','.join(features_used)} "
                f"added_pending_tags={len(added_labels)} ms={media.ai_processing_ms}"
            )
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return MediaService.serialize_media_item(media)

    @classmethod
    def trigger_preferred_ai_analysis(
        cls,
        db: Session,
        media_id: str,
        user: User,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        force: bool = False,
        enable_labels: Optional[bool] = None,
        enable_objects: Optional[bool] = None,
        enable_properties: Optional[bool] = None,
        enable_ocr: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Smart AI vision router preserving existing Cloud Vision behavior while supporting Gemini:
        - When AI_PROVIDER is explicitly 'gemini' or 'vision', runs VisionAPIService (Gemini).
        - Otherwise tries Google Cloud Vision v1 when configured & enabled; if Cloud Vision
          returns a permission/billing/config error (401/403/503) AND GEMINI_API_KEY is configured,
          falls back seamlessly to VisionAPIService (Gemini).
        """
        provider_setting = (settings.AI_PROVIDER or "mock").strip().lower()
        gemini_ready = cls.is_gemini_configured()
        cloud_vision_ready = cls.is_cloud_vision_configured()

        if provider_setting in ("gemini", "vision"):
            return cls.trigger_ai_tagging(
                db=db,
                media_id=media_id,
                user=user,
                image_bytes=image_bytes,
                mime_type=mime_type,
                force=force,
                provider_override=VisionAPIService(),
            )

        if cloud_vision_ready:
            try:
                return cls.trigger_cloud_vision_analysis(
                    db=db,
                    media_id=media_id,
                    user=user,
                    image_bytes=image_bytes,
                    mime_type=mime_type,
                    force=force,
                    enable_labels=enable_labels,
                    enable_objects=enable_objects,
                    enable_properties=enable_properties,
                    enable_ocr=enable_ocr,
                )
            except (AIProviderConfigurationError, AIProviderError) as exc:
                status_code = getattr(exc, "status_code", 500)
                if gemini_ready and (
                    isinstance(exc, AIProviderConfigurationError) or status_code in (401, 403, 503)
                ):
                    logger.warning(
                        "Cloud Vision unavailable for media %s (status=%s); falling back to Gemini Vision.",
                        media_id,
                        status_code,
                    )
                    return cls.trigger_ai_tagging(
                        db=db,
                        media_id=media_id,
                        user=user,
                        image_bytes=image_bytes,
                        mime_type=mime_type,
                        force=True,
                        provider_override=VisionAPIService(),
                    )
                raise

        if gemini_ready:
            return cls.trigger_ai_tagging(
                db=db,
                media_id=media_id,
                user=user,
                image_bytes=image_bytes,
                mime_type=mime_type,
                force=force,
                provider_override=VisionAPIService(),
            )

        if settings.CLOUD_VISION_ENABLED:
            return cls.trigger_cloud_vision_analysis(
                db=db,
                media_id=media_id,
                user=user,
                image_bytes=image_bytes,
                mime_type=mime_type,
                force=force,
                enable_labels=enable_labels,
                enable_objects=enable_objects,
                enable_properties=enable_properties,
                enable_ocr=enable_ocr,
            )

        return cls.trigger_ai_tagging(
            db=db,
            media_id=media_id,
            user=user,
            image_bytes=image_bytes,
            mime_type=mime_type,
            force=force,
        )

    @classmethod
    def _run_background_analysis(
        cls,
        runner: Callable[..., Dict[str, Any]],
        media_id: str,
        user_id: str,
        session_factory: Callable[[], Session] = SessionLocal,
        **kwargs: Any,
    ) -> None:
        db = session_factory()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning("Background AI analysis skipped: user %s not found.", user_id)
                return
            runner(db=db, media_id=media_id, user=user, **kwargs)
        except Exception as exc:
            logger.warning("Background AI analysis failed for media %s: %s", media_id, exc)
            try:
                media = db.query(Media).filter(Media.id == media_id).first()
                if media and media.ai_analysis_status == "processing":
                    media.ai_analysis_status = "failed"
                    media.ai_error_message = getattr(exc, "message", str(exc))[:500]
                    db.commit()
            except Exception:
                db.rollback()
        finally:
            db.close()

    @classmethod
    def run_cloud_vision_background_task(
        cls,
        media_id: str,
        user_id: str,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        force: bool = False,
        enable_labels: Optional[bool] = None,
        enable_objects: Optional[bool] = None,
        enable_properties: Optional[bool] = None,
        enable_ocr: Optional[bool] = None,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        """Executes Cloud Vision (or configured Gemini fallback) asynchronously via BackgroundTasks."""
        cls._run_background_analysis(
            cls.trigger_preferred_ai_analysis,
            media_id=media_id,
            user_id=user_id,
            session_factory=session_factory,
            image_bytes=image_bytes,
            mime_type=mime_type,
            force=force,
            enable_labels=enable_labels,
            enable_objects=enable_objects,
            enable_properties=enable_properties,
            enable_ocr=enable_ocr,
        )

    @classmethod
    def run_preferred_ai_background_task(
        cls,
        media_id: str,
        user_id: str,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        force: bool = False,
        enable_labels: Optional[bool] = None,
        enable_objects: Optional[bool] = None,
        enable_properties: Optional[bool] = None,
        enable_ocr: Optional[bool] = None,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        """Executes preferred AI vision analysis asynchronously via FastAPI BackgroundTasks."""
        cls._run_background_analysis(
            cls.trigger_preferred_ai_analysis,
            media_id=media_id,
            user_id=user_id,
            session_factory=session_factory,
            image_bytes=image_bytes,
            mime_type=mime_type,
            force=force,
            enable_labels=enable_labels,
            enable_objects=enable_objects,
            enable_properties=enable_properties,
            enable_ocr=enable_ocr,
        )
