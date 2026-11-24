import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.category import Category
from app.models.image_classification import ImageClassification
from app.models.image_category import ImageCategory
from app.models.image_tag import ImageTag
from app.models.favourite import Favourite
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.core.exceptions import NotFoundException, ValidationErrorException
from app.services.ai.classification_engine import (
    AIClassificationEngine,
    INITIAL_CATEGORIES,
)
from app.services.search.ai_search_service import AISearchService

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ImageManagementService:
    """
    Manual Classification and Image Management Service.
    Supports:
    - Adding/removing/updating categories with is_manual=True protection.
    - Adding/editing tags.
    - Manually correcting AI classifications.
    - Reclassifying images.
    - Updating favourites.
    - Retrieving detailed AI analysis.
    """

    @classmethod
    def get_categories(cls, db: Session) -> List[Dict[str, Any]]:
        """Returns all available categories."""
        AIClassificationEngine.ensure_categories_seeded(db)
        categories = db.query(Category).filter(Category.is_active == True).order_by(Category.name.asc()).all()
        return [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat() if c.created_at else "",
            }
            for c in categories
        ]

    @classmethod
    def get_image_analysis(cls, db: Session, media_id: str, user: Optional[User] = None) -> Dict[str, Any]:
        """Retrieves comprehensive AI classification analysis and visual metadata."""
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Image asset", identifier=media_id)

        # Get or trigger classification if not present
        classification = (
            db.query(ImageClassification)
            .filter(ImageClassification.media_id == media.id)
            .first()
        )
        if not classification:
            AIClassificationEngine.classify_image(db, media_id, user=user)
            db.refresh(media)
            classification = (
                db.query(ImageClassification)
                .filter(ImageClassification.media_id == media.id)
                .first()
            )

        categories_breakdown = []
        for ic in media.image_categories:
            if ic.category:
                categories_breakdown.append({
                    "id": ic.category.id,
                    "name": ic.category.name,
                    "confidence": ic.confidence_score,
                    "is_manual": ic.is_manual,
                })

        has_embedding = media.embedding is not None

        return {
            "media_id": media.id,
            "file_name": media.file_name,
            "status": classification.status if classification else "completed",
            "model_name": classification.model_name if classification else "gemini-1.5-flash-vision",
            "model_version": classification.model_version if classification else "v1.0",
            "ai_description": classification.description if classification else (media.ai_description or media.description),
            "detected_objects": classification.detected_objects if classification else (media.detected_objects or []),
            "keywords": classification.keywords if classification else (media.keywords or []),
            "categories": categories_breakdown,
            "overall_confidence": classification.confidence_score if classification else (media.ai_confidence or 0.90),
            "has_embedding": has_embedding,
            "embedding_dimension": media.embedding.dimension if media.embedding else None,
            "processed_at": classification.processed_at.isoformat() if classification and classification.processed_at else None,
            "created_at": media.created_at.isoformat() if media.created_at else "",
        }

    @classmethod
    def update_categories(
        cls,
        db: Session,
        media_id: str,
        category_names: List[str],
        user: User,
    ) -> Dict[str, Any]:
        """
        Manually updates the categories assigned to an image.
        User-confirmed changes are explicitly marked is_manual=True so they are
        never overwritten by automatic background re-classification.
        """
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Image asset", identifier=media_id)

        if not category_names:
            raise ValidationErrorException("An image must retain at least one category.")

        category_map = AIClassificationEngine.ensure_categories_seeded(db)

        # Remove existing categories
        db.query(ImageCategory).filter(ImageCategory.media_id == media.id).delete()

        added_names = []
        for cat_name in category_names:
            cleaned = cat_name.strip()
            cat = category_map.get(cleaned)
            if not cat:
                # Check case-insensitively or create new category
                cat = db.query(Category).filter(Category.name.ilike(cleaned)).first()
                if not cat:
                    cat = Category(name=cleaned, description=f"Custom taxonomy category: {cleaned}")
                    db.add(cat)
                    db.flush()
                    category_map[cleaned] = cat

            new_ic = ImageCategory(
                media_id=media.id,
                category_id=cat.id,
                confidence_score=1.0,
                is_manual=True,  # Explicitly marked as manual to protect from automatic overwrite
            )
            db.add(new_ic)
            added_names.append(cat.name)

        media.updated_at = utc_now()

        # Activity log for category_changed
        activity = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="category_changed",
            action_label="Classification categories updated",
            entity_type="category",
            entity_id=media.id,
            entity_title=media.file_name,
            details=f"User updated categories for {media.file_name} to: {', '.join(added_names)}.",
            metadata_json={"categories": added_names, "manual_override": True},
        )
        db.add(activity)

        db.commit()
        db.refresh(media)

        return AISearchService.serialize_media_response(media, user=user)

    @classmethod
    def update_tags(
        cls,
        db: Session,
        media_id: str,
        tags: List[str],
        user: User,
    ) -> Dict[str, Any]:
        """
        Manually updates the verified/searchable tags of an image asset.
        """
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Image asset", identifier=media_id)

        cleaned_tags = [t.strip() for t in tags if t.strip()]

        # Update MediaTag records
        # Keep rejected tags, but replace/add verified tags
        existing_tags = db.query(MediaTag).filter(MediaTag.media_id == media.id).all()
        for t in existing_tags:
            if t.tag_name not in cleaned_tags and t.verification_status != "rejected":
                db.delete(t)

        existing_names = {t.tag_name.lower() for t in db.query(MediaTag).filter(MediaTag.media_id == media.id).all()}
        for tag_name in cleaned_tags:
            if tag_name.lower() not in existing_names:
                new_tag = MediaTag(
                    media_id=media.id,
                    tag_name=tag_name,
                    tag_source="manual",
                    confidence_score=1.0,
                    verification_status="verified",
                    reviewed_by=user.full_name,
                    reviewed_at=utc_now(),
                )
                db.add(new_tag)

        # Synchronize image_tags
        db.query(ImageTag).filter(ImageTag.media_id == media.id).delete()
        for tag_name in cleaned_tags:
            new_it = ImageTag(
                media_id=media.id,
                tag_name=tag_name,
                tag_source="manual",
                confidence_score=1.0,
                verification_status="verified",
                reviewed_by=user.full_name,
                reviewed_at=utc_now(),
            )
            db.add(new_it)

        media.keywords = cleaned_tags
        media.updated_at = utc_now()

        # Activity log for tags_modified
        activity = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="tags_modified",
            action_label="Image tags modified",
            entity_type="tag",
            entity_id=media.id,
            entity_title=media.file_name,
            details=f"Modified tags for {media.file_name}: {', '.join(cleaned_tags)}.",
            metadata_json={"tags": cleaned_tags},
        )
        db.add(activity)

        db.commit()
        db.refresh(media)

        return AISearchService.serialize_media_response(media, user=user)

    @classmethod
    def reclassify_image(
        cls,
        db: Session,
        media_id: str,
        user: User,
    ) -> Dict[str, Any]:
        """
        Triggers AI reclassification of visual content while strictly preserving manual categories.
        """
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Image asset", identifier=media_id)

        result = AIClassificationEngine.classify_image(
            db=db,
            media_id=media_id,
            user=user,
            force_reclassify=True,
        )

        db.refresh(media)
        return AISearchService.serialize_media_response(media, user=user)

    @classmethod
    def toggle_favourite(
        cls,
        db: Session,
        media_id: str,
        user: User,
    ) -> Dict[str, Any]:
        """
        Toggles the favourite state of an image asset for the authenticated user.
        """
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Image asset", identifier=media_id)

        fav = (
            db.query(Favourite)
            .filter(Favourite.user_id == user.id, Favourite.media_id == media.id)
            .first()
        )

        if fav:
            db.delete(fav)
            is_fav = False
            action = "favourite_removed"
            action_desc = "Removed from favourites"
        else:
            new_fav = Favourite(
                user_id=user.id,
                media_id=media.id,
            )
            db.add(new_fav)
            is_fav = True
            action = "favourite_added"
            action_desc = "Added to favourites"

        activity = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action=action,
            action_label=action_desc,
            entity_type="media",
            entity_id=media.id,
            entity_title=media.file_name,
            details=f"{user.full_name} {action_desc.lower()}: {media.file_name}.",
            metadata_json={"is_favourite": is_fav},
        )
        db.add(activity)

        db.commit()
        db.refresh(media)

        resp = AISearchService.serialize_media_response(media, user=user)
        resp["is_favourite"] = is_fav
        return resp
