import logging
import math
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy import or_, and_, desc, asc
from sqlalchemy.orm import Session, joinedload

from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.category import Category
from app.models.image_classification import ImageClassification
from app.models.image_category import ImageCategory
from app.models.image_embedding import ImageEmbedding
from app.models.favourite import Favourite
from app.models.user import User
from app.services.ai.classification_engine import (
    compute_dense_text_embedding,
    cosine_similarity,
    EMBEDDING_DIM,
)

logger = logging.getLogger(__name__)


class AISearchService:
    """
    AI-Powered Multi-Modal Search Engine for CWS SMART ARCHIVE.
    Supports:
    1. Keyword Search: across filenames, AI descriptions, keywords, tags, categories, and metadata.
    2. Visual Search: matches specific visual concepts, objects, and scene elements.
    3. Semantic Search: natural language queries evaluated against 128-dimensional vector embeddings.
    4. Combined Filters: category, date range, storage source, favourites, and pagination.
    """

    @classmethod
    def serialize_media_response(
        cls,
        media: Media,
        user: Optional[User] = None,
        relevance_score: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Converts Media instance to the enriched unified format expected by both API & frontend."""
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

        # Tags breakdown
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
                "confidence": tag.confidence_score,
                "status": status_label,
                "reviewedBy": tag.reviewed_by,
                "reviewedAt": tag.reviewed_at.isoformat() if tag.reviewed_at else None,
            })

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
            "usage_rights_status": media.usage_rights_status,
            "storage_source": media.storage_source or "google_drive",
            "is_favourite": is_favourite,
            "relevance_score": round(relevance_score, 4) if relevance_score is not None else None,
            "created_at": media.created_at.isoformat() if media.created_at else "",
            "updated_at": media.updated_at.isoformat() if media.updated_at else "",
        }

    @classmethod
    def search_images(
        cls,
        db: Session,
        query: Optional[str] = None,
        search_mode: str = "keyword",  # 'keyword', 'visual', 'nlp' / 'semantic', or 'all'
        category: Optional[str] = None,
        storage_source: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        favourite_only: bool = False,
        media_type: Optional[str] = None,
        sort_by: Optional[str] = "recently_indexed",
        page: int = 1,
        page_size: int = 20,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Executes unified AI search across image assets with multi-modal scoring and ranking.
        """
        clean_query = (query or "").strip()
        mode = (search_mode or "keyword").lower()

        base_query = db.query(Media).options(
            joinedload(Media.tags),
            joinedload(Media.image_categories).joinedload(ImageCategory.category),
            joinedload(Media.embedding),
            joinedload(Media.favourites),
        )

        # Multi-user data privacy isolation: unshared files visible only to owner
        if user and user.role != "admin":
            base_query = base_query.filter(
                or_(
                    Media.is_shared == True,
                    Media.owner_user_id == user.id,
                    Media.owner_user_id.is_(None),
                )
            )

        # 1. Apply Categorical & Structural Filters
        if category and category.lower() != "all":
            matching_cat = db.query(Category).filter(Category.name.ilike(category)).first()
            if matching_cat:
                base_query = base_query.join(ImageCategory, ImageCategory.media_id == Media.id).filter(
                    ImageCategory.category_id == matching_cat.id
                )
            else:
                base_query = base_query.filter(Media.programme.ilike(f"%{category}%"))

        if storage_source and storage_source.lower() != "all":
            base_query = base_query.filter(Media.storage_source == storage_source.lower())

        if media_type and media_type.lower() != "all":
            base_query = base_query.filter(Media.media_type == media_type.lower())

        if date_from:
            base_query = base_query.filter(Media.capture_date >= date_from)

        if date_to:
            base_query = base_query.filter(Media.capture_date <= date_to)

        if favourite_only and user:
            base_query = base_query.join(Favourite, Favourite.media_id == Media.id).filter(
                Favourite.user_id == user.id
            )

        all_candidates: List[Media] = base_query.all()
        scored_results: List[Tuple[Media, float]] = []

        # If no query string provided, rank by standard sorting
        if not clean_query:
            scored_results = [(m, 1.0) for m in all_candidates]
            return cls._paginate_and_sort_results(
                scored_results=scored_results,
                sort_by=sort_by,
                page=page,
                page_size=page_size,
                user=user,
            )

        # =========================================================================
        # SEARCH EXECUTION BY MODE
        # =========================================================================

        # A. Semantic Search (Natural Language Vector Search)
        if mode in ("nlp", "semantic", "natural"):
            query_vector = compute_dense_text_embedding(clean_query, dim=EMBEDDING_DIM)

            for media in all_candidates:
                # Retrieve precomputed embedding or compute on the fly
                vec = None
                if media.embedding and media.embedding.embedding_vector:
                    vec = media.embedding.embedding_vector
                else:
                    embed_text = f"{media.file_name} {media.description or ''} {media.ai_description or ''} {' '.join(media.detected_objects or [])}"
                    vec = compute_dense_text_embedding(embed_text, dim=EMBEDDING_DIM)

                sim = cosine_similarity(query_vector, vec)
                # Boost if query tokens also appear in metadata
                text_content = f"{media.file_name} {media.description or ''} {media.ai_description or ''} {' '.join(media.detected_objects or [])}".lower()
                keyword_boost = 0.15 if any(t in text_content for t in clean_query.lower().split()) else 0.0
                total_score = sim + keyword_boost

                scored_results.append((media, total_score))

        # B. Visual Search (Concept & Object Detection Matching)
        elif mode in ("visual", "objects"):
            query_tokens = [t.lower() for t in clean_query.split() if len(t) > 2]

            for media in all_candidates:
                score = 0.0
                detected = [str(o).lower() for o in (media.detected_objects or [])]
                desc_text = (media.ai_description or media.description or "").lower()

                for token in query_tokens:
                    # Direct match on detected objects has highest weight
                    for obj in detected:
                        if token in obj:
                            score += 2.5
                        elif obj in token:
                            score += 2.0

                    # Match in AI visual description
                    if token in desc_text:
                        score += 1.0

                    # Match in tags
                    for t in media.tags:
                        if token in t.tag_name.lower():
                            score += 1.2

                # If concept is a category name
                for ic in media.image_categories:
                    if ic.category and any(token in ic.category.name.lower() for token in query_tokens):
                        score += 1.5

                if score > 0.0 or not query_tokens:
                    scored_results.append((media, score))

        # C. Keyword Search & All-Mode (Default)
        else:
            q_lower = clean_query.lower()
            q_tokens = q_lower.split()

            for media in all_candidates:
                score = 0.0
                fname = media.file_name.lower()
                desc_text = f"{media.description or ''} {media.ai_description or ''}".lower()
                kw_list = [str(k).lower() for k in (media.keywords or [])]
                obj_list = [str(o).lower() for o in (media.detected_objects or [])]
                tags_list = [t.tag_name.lower() for t in media.tags]
                cat_list = [ic.category.name.lower() for ic in media.image_categories if ic.category]
                species_common = (media.species_common or "").lower()
                photographer = (media.photographer or "").lower()
                location = (media.location or "").lower()

                # Exact filename match
                if q_lower in fname:
                    score += 5.0
                # Exact match in tags
                if any(q_lower == t for t in tags_list):
                    score += 4.0
                # Exact match in categories
                if any(q_lower == c for c in cat_list):
                    score += 3.5
                # Exact match in species
                if q_lower in species_common:
                    score += 4.0

                for token in q_tokens:
                    if token in fname:
                        score += 2.0
                    if any(token in t for t in tags_list):
                        score += 1.5
                    if any(token in c for c in cat_list):
                        score += 1.5
                    if any(token in o for o in obj_list):
                        score += 1.5
                    if any(token in k for k in kw_list):
                        score += 1.2
                    if token in desc_text:
                        score += 1.0
                    if token in location or token in photographer:
                        score += 1.0

                if score > 0.0:
                    scored_results.append((media, score))

        # Sort scored results by score descending
        scored_results.sort(key=lambda x: x[1], reverse=True)

        return cls._paginate_and_sort_results(
            scored_results=scored_results,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
            user=user,
            is_scored=True,
        )

    @classmethod
    def _paginate_and_sort_results(
        cls,
        scored_results: List[Tuple[Media, float]],
        sort_by: Optional[str],
        page: int,
        page_size: int,
        user: Optional[User],
        is_scored: bool = False,
    ) -> Dict[str, Any]:
        """Applies sorting (if not strictly relevance scored), pagination, and serialization."""
        total = len(scored_results)

        # Apply custom sort criteria only when not searching with high score differentiation
        if sort_by and not is_scored:
            if sort_by == "name_asc":
                scored_results.sort(key=lambda x: x[0].file_name.lower())
            elif sort_by == "oldest_capture":
                scored_results.sort(key=lambda x: x[0].capture_date or "")
            elif sort_by == "newest_capture":
                scored_results.sort(key=lambda x: x[0].capture_date or "", reverse=True)
            elif sort_by == "highest_confidence":
                scored_results.sort(key=lambda x: x[0].ai_confidence or 0.0, reverse=True)
            elif sort_by in ("recently_indexed", "recently_added"):
                scored_results.sort(key=lambda x: x[0].created_at or utc_now(), reverse=True)

        start = (page - 1) * page_size
        end = start + page_size
        page_slice = scored_results[start:end]

        items = [
            cls.serialize_media_response(media=m, user=user, relevance_score=score)
            for m, score in page_slice
        ]

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "success": True,
        }
