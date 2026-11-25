from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import or_, and_, desc, asc
from sqlalchemy.orm import Session, selectinload
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.models.category import Category
from app.models.image_category import ImageCategory
from app.models.favourite import Favourite
from app.core.exceptions import NotFoundException, DuplicateResourceException, PermissionDeniedException


class MediaService:
    @staticmethod
    def apply_scope_filter(query, user: Optional[User]):
        """Restricts media queries to records the user is authorized to access."""
        if user and user.role.lower() != "admin":
            query = query.filter(
                or_(
                    Media.owner_user_id == user.id,
                    Media.is_shared == True,
                    Media.owner_user_id.is_(None),
                )
            )
        return query

    @staticmethod
    def ensure_media_access(media: Media, user: Optional[User]) -> None:
        """Raises PermissionDeniedException if user cannot access a private Drive asset."""
        if (
            user
            and user.role.lower() != "admin"
            and not media.is_shared
            and media.owner_user_id
            and media.owner_user_id != user.id
        ):
            raise PermissionDeniedException("access this private Drive asset (restricted to owner or admin)")

    @staticmethod
    def serialize_media_item(media: Media) -> Dict[str, Any]:
        """Convert a Media ORM instance into the unified dictionary representation."""
        detailed_tags = []
        ai_suggested_tags = []
        verified_tags = []

        for tag in media.tags:
            status_label = "suggested"
            if tag.verification_status in ("verified", "approved"):
                status_label = "approved"
                verified_tags.append(tag.tag_name)
            elif tag.verification_status == "rejected":
                status_label = "rejected"
            else:
                status_label = "suggested"
                if tag.tag_source == "ai":
                    ai_suggested_tags.append(tag.tag_name)

            detailed_tags.append({
                "id": tag.id,
                "name": tag.tag_name,
                "source": tag.tag_source,
                "category": tag.tag_category,
                "confidence": tag.confidence_score,
                "status": status_label,
                "reviewedBy": tag.reviewed_by,
                "reviewedAt": tag.reviewed_at.isoformat() if tag.reviewed_at else None,
            })

        # Categories
        categories = []
        if media.image_categories:
            categories = [ic.category.name for ic in media.image_categories if ic.category]
        elif media.programme:
            categories = [media.programme]
        if not categories:
            categories = ["Nature & Wildlife"]

        # Detected objects
        detected_objects = []
        if media.detected_objects and isinstance(media.detected_objects, list):
            detected_objects = list(media.detected_objects)
        elif media.species_common:
            detected_objects = [media.species_common, "Wildlife"]

        # Favourite status
        is_favourite = False
        if user and media.favourites:
            is_favourite = any(f.user_id == user.id for f in media.favourites)

        confidence_val = media.ai_confidence or (
            max([ic.confidence_score for ic in media.image_categories], default=0.92)
            if media.image_categories else 0.92
        )

        return {
            "id": media.id,
            "drive_file_id": media.drive_file_id,
            "file_name": media.file_name,
            "drive_url": media.drive_url,
            "thumbnail_url": media.thumbnail_url,
            "drive_thumbnail_link": media.thumbnail_url,
            "preview_url": media.preview_url,
            "mime_type": media.mime_type,
            "media_type": media.media_type,
            "file_size_bytes": media.file_size_bytes,
            "description": media.description or media.ai_description or "",
            "ai_description": media.ai_description or media.description or "",
            "species_common": media.species_common,
            "species_scientific": media.species_scientific,
            "location": media.location,
            "capture_date": media.capture_date,
            "photographer": media.photographer,
            "programme": media.programme,
            "keywords": media.keywords if isinstance(media.keywords, list) else [],
            "ai_suggested_tags": list(dict.fromkeys(ai_suggested_tags)),
            "verified_tags": list(dict.fromkeys(verified_tags)),
            "detailed_tags": detailed_tags,
            "categories": categories,
            "detected_objects": detected_objects,
            "visual_elements": detected_objects,
            "ai_confidence": round(confidence_val, 2),
            "review_status": media.review_status,
            "ai_analysis_status": getattr(media, "ai_analysis_status", "not_analyzed") or "not_analyzed",
            "ai_model": getattr(media, "ai_model", None),
            "ai_processing_ms": getattr(media, "ai_processing_ms", None),
            "ai_analyzed_at": media.ai_analyzed_at.isoformat() if getattr(media, "ai_analyzed_at", None) else None,
            "ai_error_message": getattr(media, "ai_error_message", None),
            "ai_categories": media.ai_categories if isinstance(getattr(media, "ai_categories", None), list) else [],
            "ai_wildlife_metadata": getattr(media, "ai_wildlife_metadata", None),
            "usage_rights_status": media.usage_rights_status,
            "usage_license": media.usage_license,
            "credit_requirements": media.credit_requirements,
            "consent_status": media.consent_status,
            "owner_user_id": media.owner_user_id,
            "drive_connection_id": media.drive_connection_id,
            "is_shared": media.is_shared,
            "storage_source": media.storage_source or "google_drive",
            "is_favourite": is_favourite,
            "created_at": media.created_at.isoformat() if media.created_at else "",
            "updated_at": media.updated_at.isoformat() if media.updated_at else "",
        }

    @classmethod
    def get_media_list(
        cls,
        db: Session,
        search: Optional[str] = None,
        search_mode: Optional[str] = "keyword",
        category: Optional[str] = None,
        storage_source: Optional[str] = None,
        media_type: Optional[str] = None,
        species: Optional[str] = None,
        location: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        photographer: Optional[str] = None,
        programme: Optional[str] = None,
        review_status: Optional[str] = None,
        usage_rights: Optional[str] = None,
        favourite_only: bool = False,
        sort_by: Optional[str] = "recently_indexed",
        page: int = 1,
        page_size: int = 20,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        query = db.query(Media).options(selectinload(Media.tags))

        # Enforce multi-user isolation: personal unshared drive files are private to owner
        query = cls.apply_scope_filter(query, user)

        # Filters
        if category and category.lower() != "all":
            matching_cat = db.query(Category).filter(Category.name.ilike(category)).first()
            if matching_cat:
                query = query.join(ImageCategory, ImageCategory.media_id == Media.id).filter(
                    ImageCategory.category_id == matching_cat.id
                )
            else:
                query = query.filter(Media.programme.ilike(f"%{category}%"))

        if storage_source and storage_source.lower() != "all":
            query = query.filter(Media.storage_source == storage_source.lower())

        if favourite_only and user:
            query = query.join(Favourite, Favourite.media_id == Media.id).filter(
                Favourite.user_id == user.id
            )

        if media_type and media_type.lower() != "all":
            query = query.filter(Media.media_type == media_type.lower())

        if review_status and review_status.lower() != "all":
            query = query.filter(Media.review_status == review_status.lower())

        if usage_rights and usage_rights.lower() != "all":
            query = query.filter(Media.usage_rights_status == usage_rights.lower())

        if species:
            s_term = f"%{species.lower()}%"
            query = query.filter(
                or_(
                    Media.species_common.ilike(s_term),
                    Media.species_scientific.ilike(s_term),
                )
            )

        if location:
            query = query.filter(Media.location.ilike(f"%{location.lower()}%"))

        if photographer:
            query = query.filter(Media.photographer.ilike(f"%{photographer.lower()}%"))

        if programme:
            query = query.filter(Media.programme.ilike(f"%{programme.lower()}%"))

        if date_from:
            query = query.filter(Media.capture_date >= date_from)

        if date_to:
            query = query.filter(Media.capture_date <= date_to)

        # Total count
        total = query.count()

        # Sorting
        if sort_by == "name_asc":
            query = query.order_by(asc(Media.file_name))
        elif sort_by == "oldest_capture":
            query = query.order_by(asc(Media.capture_date))
        elif sort_by == "name_asc":
            query = query.order_by(asc(Media.file_name))
        elif sort_by == "name_desc":
            query = query.order_by(desc(Media.file_name))
        elif sort_by == "recently_updated":
            query = query.order_by(desc(Media.updated_at))
        else:  # recently_indexed
            query = query.order_by(desc(Media.created_at))

        items = query.offset((page - 1) * page_size).limit(page_size).all()

        return {
            "items": [cls.serialize_media_item(m, user=user) for m in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "success": True,
        }

    @classmethod
    def get_media_by_id(cls, db: Session, media_id: str, user: Optional[User] = None) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        return cls.serialize_media_item(media)

    @classmethod
    def create_media(cls, db: Session, data: Dict[str, Any], user: User) -> Dict[str, Any]:
        existing = db.query(Media).filter(Media.drive_file_id == data["drive_file_id"]).first()
        if existing:
            raise DuplicateResourceException("Media", "drive_file_id", data["drive_file_id"])

        try:
            payload = dict(data)
            payload.setdefault("owner_user_id", user.id)
            media = Media(**payload)
            db.add(media)
            db.flush()

            # Log creation activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="media_created",
                action_label="Indexed new media record",
                entity_type="media",
                entity_id=media.id,
                entity_title=media.file_name,
                details=f"Added media item {media.file_name} from Drive reference.",
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_media_item(media, user=user)

    @classmethod
    def update_media(cls, db: Session, media_id: str, updates: Dict[str, Any], user: User) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)

        try:
            # Apply provided fields
            changed_fields = []
            for key, value in updates.items():
                if value is not None and hasattr(media, key):
                    setattr(media, key, value)
                    changed_fields.append(key)

            media.updated_at = datetime.now(timezone.utc)

            # Record activity log
            log_details = f"Updated metadata fields: {', '.join(changed_fields)}." if changed_fields else "Updated media metadata."
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="media_updated",
                action_label="Updated media metadata",
                entity_type="media",
                entity_id=media.id,
                entity_title=media.file_name,
                details=log_details,
            )
            db.add(log)
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_media_item(media, user=user)

    @classmethod
    def delete_media(cls, db: Session, media_id: str, user: User) -> Dict[str, Any]:
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)

        try:
            file_name = media.file_name
            drive_file_id = media.drive_file_id
            db.delete(media)

            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="media_deleted",
                action_label="Removed media index record",
                entity_type="media",
                entity_id=media_id,
                entity_title=file_name,
                details=f"Removed index entry for Drive file {drive_file_id}. Original file in Google Drive was untouched.",
            )
            db.add(log)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return {
            "success": True,
            "message": f"Successfully un-indexed '{file_name}'. Original Drive file was not modified.",
        }

    @classmethod
    def get_media_tags_breakdown(cls, db: Session, media_id: str, user: Optional[User] = None) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)

        ai_suggested = []
        verified = []
        rejected = []

        for tag in media.tags:
            tag_data = {
                "id": tag.id,
                "name": tag.tag_name,
                "confidence": tag.confidence_score,
                "source": tag.tag_source,
                "status": tag.verification_status,
                "reviewed_by": tag.reviewed_by,
                "reviewed_at": tag.reviewed_at.isoformat() if tag.reviewed_at else None,
            }
            if tag.verification_status in ("verified", "approved"):
                verified_tags.append(tag_data)
            elif tag.verification_status == "pending" and tag.tag_source == "ai":
                ai_tags.append(tag_data)

        return {
            "media_id": media.id,
            "file_name": media.file_name,
            "ai_suggested": ai_tags,
            "verified": verified_tags,
            "success": True,
        }
