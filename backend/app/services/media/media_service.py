import logging
import re
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone
from urllib.parse import urlsplit
import httpx
from sqlalchemy import or_, and_, desc, asc, cast, func, Text
from sqlalchemy.orm import Session, selectinload
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.core.exceptions import (
    CWSException,
    NotFoundException,
    DuplicateResourceException,
    PermissionDeniedException,
)
from app.services.media.rights_service import RightsPolicyService, PROTECTED_RIGHTS_FIELDS

_DRIVE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,128}$")
_DRIVE_URL_HOSTS = {"drive.google.com", "docs.google.com"}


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
    def is_valid_source_url(raw_url: Optional[str], *, allow_external_https: bool = False) -> bool:
        cleaned = (raw_url or "").strip()
        if not cleaned:
            return False
        lower = cleaned.lower()
        if "example.invalid" in lower or "/file/d//view" in lower or "localhost" in lower or "127.0.0.1" in lower:
            return False
        try:
            parsed = urlsplit(cleaned)
        except Exception:
            return False
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("https", "http") or not host:
            return False
        if not allow_external_https and host not in _DRIVE_URL_HOSTS:
            return False
        if allow_external_https and "." not in host:
            return False
        clean_path = parsed.path.strip("/")
        segments = [seg.lower() for seg in clean_path.split("/") if seg]
        if any(
            seg in ("x", "invalid", "missing", "unavailable", "none", "unknown", "null", "undefined")
            for seg in segments
        ):
            return False
        if host in _DRIVE_URL_HOSTS:
            return bool(parsed.query or clean_path)
        return True

    @classmethod
    def _is_valid_drive_url(cls, raw_url: str) -> bool:
        return cls.is_valid_source_url(raw_url, allow_external_https=False)

    @classmethod
    def resolve_fact_source_reference(
        cls,
        *,
        source_url: Optional[str],
        drive_file_id: Optional[str],
    ) -> Dict[str, Any]:
        """
        Resolves an institutional fact's original source link safely without fabricating URLs.
        Prefers a validated explicit URL and falls back to Drive view URL only for valid Drive IDs.
        """
        clean_url = (source_url or "").strip()
        clean_id = (drive_file_id or "").strip()
        is_drive_id = bool(
            clean_id
            and _DRIVE_ID_PATTERN.match(clean_id)
            and clean_id.lower() not in ("x", "invalid", "missing", "unavailable", "none")
        )
        if cls.is_valid_source_url(clean_url, allow_external_https=True):
            host = (urlsplit(clean_url).hostname or "").lower()
            provider = "google_drive" if host in _DRIVE_URL_HOSTS else "external_archive"
            return {
                "source_provider": provider,
                "drive_file_id": clean_id or None,
                "original_url": clean_url,
                "source_available": True,
                "display_url": clean_url,
            }
        if is_drive_id and not clean_url:
            canonical = f"https://drive.google.com/file/d/{clean_id}/view"
            return {
                "source_provider": "google_drive",
                "drive_file_id": clean_id,
                "original_url": canonical,
                "source_available": True,
                "display_url": canonical,
            }
        return {
            "source_provider": "google_drive" if is_drive_id else None,
            "drive_file_id": clean_id or None,
            "original_url": None,
            "source_available": False,
            "display_url": "Original source unavailable",
        }

    @classmethod
    def resolve_original_source(cls, media: Media) -> Dict[str, Any]:
        """
        Deterministically resolves a media record's canonical Google Drive source URL
        without ever fabricating links when source references are missing or invalid.
        Prefers verified Drive `webViewLink` (`drive_url`) over fallback `/file/d/{id}/view`.
        """
        drive_file_id = (getattr(media, "drive_file_id", None) or "").strip()
        raw_url = (getattr(media, "drive_url", None) or "").strip()
        raw_provider = getattr(media, "source_provider", None)
        provider = (raw_provider if raw_provider is not None else "google_drive").strip()
        parent_folder_id = (getattr(media, "parent_folder_id", None) or "").strip() or None

        has_valid_id = bool(
            drive_file_id
            and _DRIVE_ID_PATTERN.match(drive_file_id)
            and drive_file_id.lower() not in ("x", "invalid", "missing", "unavailable", "none", "unknown", "null", "undefined")
        )
        has_valid_url = cls._is_valid_drive_url(raw_url)

        if has_valid_url and (not raw_provider or provider == "google_drive"):
            return {
                "source_provider": provider or "google_drive",
                "drive_file_id": drive_file_id or None,
                "parent_folder_id": parent_folder_id,
                "original_url": raw_url,
                "url_source": "webview_link",
                "source_available": True,
            }

        if not raw_url and has_valid_id and provider == "google_drive":
            return {
                "source_provider": "google_drive",
                "drive_file_id": drive_file_id,
                "parent_folder_id": parent_folder_id,
                "original_url": f"https://drive.google.com/file/d/{drive_file_id}/view",
                "url_source": "drive_file_id",
                "source_available": True,
            }

        return {
            "source_provider": provider or None,
            "drive_file_id": drive_file_id or None,
            "parent_folder_id": parent_folder_id,
            "original_url": None,
            "url_source": "unavailable",
            "source_available": False,
        }

    @classmethod
    def serialize_media_item(cls, media: Media) -> Dict[str, Any]:
        """Convert a Media ORM instance into the unified dictionary representation."""
        source_ref = cls.resolve_original_source(media)
        rights_state = RightsPolicyService.resolve_rights_state(media)
        detailed_tags = []
        ai_suggested_tags = []
        verified_tags = []

        for tag in media.tags:
            # Map status representation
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

        return {
            "id": media.id,
            "drive_file_id": media.drive_file_id,
            "source_provider": source_ref["source_provider"] or "google_drive",
            "parent_folder_id": source_ref["parent_folder_id"],
            "file_name": media.file_name,
            "drive_url": media.drive_url,
            "original_url": source_ref["original_url"],
            "source_available": source_ref["source_available"],
            "thumbnail_url": media.thumbnail_url,
            "preview_url": media.preview_url,
            "thumbnail_endpoint": f"/api/media/{media.id}/content?variant=thumbnail" if media.id else None,
            "preview_endpoint": f"/api/media/{media.id}/content?variant=preview" if media.id else None,
            "mime_type": media.mime_type,
            "media_type": media.media_type,
            "file_size_bytes": media.file_size_bytes,
            "description": media.description or "",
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
            "review_status": media.review_status,
            "ai_analysis_status": getattr(media, "ai_analysis_status", "not_analyzed") or "not_analyzed",
            "ai_model": getattr(media, "ai_model", None),
            "ai_processing_ms": getattr(media, "ai_processing_ms", None),
            "ai_analyzed_at": media.ai_analyzed_at.isoformat() if getattr(media, "ai_analyzed_at", None) else None,
            "ai_error_message": getattr(media, "ai_error_message", None),
            "ai_categories": media.ai_categories if isinstance(getattr(media, "ai_categories", None), list) else [],
            "ai_wildlife_metadata": getattr(media, "ai_wildlife_metadata", None),
            "usage_rights_status": rights_state["usage_rights_status"],
            "usage_license": media.usage_license,
            "credit_requirements": media.credit_requirements,
            "consent_status": media.consent_status,
            "copyright_holder": getattr(media, "copyright_holder", None),
            "usage_restrictions": getattr(media, "usage_restrictions", None),
            "rights_source": getattr(media, "rights_source", None),
            "rights_notes": getattr(media, "rights_notes", None),
            "rights_verified": rights_state["rights_verified"],
            "rights_verified_by": rights_state["rights_verified_by"],
            "rights_verified_at": rights_state["rights_verified_at"],
            "external_use_eligible": rights_state["external_use_eligible"],
            "external_use_status": rights_state["external_use_status"],
            "external_use_block_reason": rights_state["external_use_block_reason"],
            "external_use_approved_by": rights_state["external_use_approved_by"],
            "external_use_approved_at": rights_state["external_use_approved_at"],
            "owner_user_id": media.owner_user_id,
            "drive_connection_id": media.drive_connection_id,
            "is_shared": media.is_shared,
            "source_created_at": media.source_created_at.isoformat() if getattr(media, "source_created_at", None) else None,
            "source_modified_at": media.source_modified_at.isoformat() if getattr(media, "source_modified_at", None) else None,
            "last_synced_at": media.last_synced_at.isoformat() if getattr(media, "last_synced_at", None) else None,
            "created_at": media.created_at.isoformat() if media.created_at else "",
            "updated_at": media.updated_at.isoformat() if media.updated_at else "",
        }

    @staticmethod
    def _escape_like(value: str) -> str:
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    @staticmethod
    def _normalize_filter_value(value: Optional[str]) -> Optional[str]:
        clean = (value or "").strip()
        if not clean or clean.lower() == "all":
            return None
        return clean

    @classmethod
    def get_filter_options(
        cls,
        db: Session,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Derives available filter options strictly from indexed records accessible to the user.
        Never fabricates or hardcodes sample values.
        """
        from app.services.ai.base import ALLOWED_CATEGORIES_MAP

        scoped_query = cls.apply_scope_filter(
            db.query(
                Media.id,
                Media.species_common,
                Media.species_scientific,
                Media.location,
                Media.photographer,
                Media.programme,
                Media.ai_categories,
            ),
            user,
        )
        rows = scoped_query.all()

        def _collect() -> tuple[Dict[str, str], Dict[str, str], Dict[str, str], Dict[str, str], Dict[str, str]]:
            return {}, {}, {}, {}, {}

        species_map, location_map, photographer_map, programme_map, category_map = _collect()
        accessible_ids: List[str] = []

        def _add_opt(bucket: Dict[str, str], raw: Optional[str]) -> None:
            clean = (raw or "").strip()
            if clean and clean.lower() not in ("not specified", "unknown", "none", "unrecorded"):
                bucket.setdefault(clean.lower(), clean)

        for row in rows:
            accessible_ids.append(row.id)
            _add_opt(species_map, row.species_common)
            _add_opt(species_map, row.species_scientific)
            _add_opt(location_map, row.location)
            _add_opt(photographer_map, row.photographer)
            _add_opt(programme_map, row.programme)
            if isinstance(row.ai_categories, list):
                for cat in row.ai_categories:
                    if isinstance(cat, dict):
                        _add_opt(category_map, cat.get("name"))

        if accessible_ids:
            tag_rows = (
                db.query(MediaTag.tag_name, MediaTag.tag_category)
                .filter(
                    and_(
                        MediaTag.media_id.in_(accessible_ids),
                        MediaTag.verification_status.in_(["verified", "approved", "pending"]),
                    )
                )
                .all()
            )
            for tag_name, tag_category in tag_rows:
                clean_tag = (tag_name or "").strip()
                if not clean_tag:
                    continue
                if tag_category == "category" or clean_tag.lower() in ALLOWED_CATEGORIES_MAP:
                    _add_opt(category_map, clean_tag)

        return {
            "success": True,
            "species": sorted(species_map.values(), key=str.lower),
            "locations": sorted(location_map.values(), key=str.lower),
            "photographers": sorted(photographer_map.values(), key=str.lower),
            "programmes": sorted(programme_map.values(), key=str.lower),
            "categories": sorted(category_map.values(), key=str.lower),
            "total_accessible": len(accessible_ids),
        }

    @classmethod
    def get_media_list(
        cls,
        db: Session,
        search: Optional[str] = None,
        category: Optional[str] = None,
        media_type: Optional[str] = None,
        species: Optional[str] = None,
        location: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        photographer: Optional[str] = None,
        programme: Optional[str] = None,
        review_status: Optional[str] = None,
        usage_rights: Optional[str] = None,
        sort_by: Optional[str] = "recently_indexed",
        page: int = 1,
        page_size: int = 20,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        query = db.query(Media).options(selectinload(Media.tags))

        # Enforce multi-user isolation: personal unshared drive files are private to owner
        query = cls.apply_scope_filter(query, user)

        # Filters
        clean_media_type = cls._normalize_filter_value(media_type)
        if clean_media_type:
            query = query.filter(Media.media_type == clean_media_type.lower())

        clean_review = cls._normalize_filter_value(review_status)
        if clean_review:
            query = query.filter(Media.review_status == clean_review.lower())

        clean_rights = cls._normalize_filter_value(usage_rights)
        if clean_rights:
            rights_val = clean_rights.lower()
            if rights_val == "cleared":
                query = query.filter(
                    and_(Media.usage_rights_status == "cleared", Media.rights_verified_at.isnot(None))
                )
            elif rights_val in ("pending_verification", "known"):
                query = query.filter(
                    or_(
                        Media.usage_rights_status.in_(["pending_verification", "known"]),
                        and_(Media.usage_rights_status == "cleared", Media.rights_verified_at.is_(None)),
                    )
                )
            elif rights_val == "unknown":
                query = query.filter(
                    or_(
                        Media.usage_rights_status == "unknown",
                        Media.usage_rights_status.is_(None),
                        ~Media.usage_rights_status.in_(
                            ["cleared", "restricted", "unclear", "pending_verification", "known"]
                        ),
                    )
                )
            else:
                query = query.filter(Media.usage_rights_status == rights_val)

        clean_category = cls._normalize_filter_value(category)
        if clean_category:
            escaped_cat = cls._escape_like(clean_category.lower())
            cat_tag_matches = (
                db.query(MediaTag.media_id)
                .filter(
                    and_(
                        MediaTag.tag_name.ilike(escaped_cat, escape="\\"),
                        MediaTag.verification_status.in_(["verified", "approved", "pending"]),
                    )
                )
                .subquery()
            )
            query = query.filter(
                or_(
                    func.coalesce(cast(Media.ai_categories, Text), "").ilike(
                        f'%"{escaped_cat}"%', escape="\\"
                    ),
                    Media.id.in_(cat_tag_matches.select()),
                )
            )

        clean_species = cls._normalize_filter_value(species)
        if clean_species:
            s_term = f"%{cls._escape_like(clean_species.lower())}%"
            query = query.filter(
                or_(
                    Media.species_common.ilike(s_term, escape="\\"),
                    Media.species_scientific.ilike(s_term, escape="\\"),
                )
            )

        clean_location = cls._normalize_filter_value(location)
        if clean_location:
            query = query.filter(Media.location.ilike(f"%{cls._escape_like(clean_location.lower())}%", escape="\\"))

        clean_photographer = cls._normalize_filter_value(photographer)
        if clean_photographer:
            query = query.filter(
                Media.photographer.ilike(f"%{cls._escape_like(clean_photographer.lower())}%", escape="\\")
            )

        clean_programme = cls._normalize_filter_value(programme)
        if clean_programme:
            query = query.filter(Media.programme.ilike(f"%{cls._escape_like(clean_programme.lower())}%", escape="\\"))

        clean_date_from = cls._normalize_filter_value(date_from)
        if clean_date_from:
            query = query.filter(
                and_(
                    Media.capture_date.isnot(None),
                    Media.capture_date != "",
                    func.substr(Media.capture_date, 1, 10) >= clean_date_from[:10],
                )
            )

        clean_date_to = cls._normalize_filter_value(date_to)
        if clean_date_to:
            query = query.filter(
                and_(
                    Media.capture_date.isnot(None),
                    Media.capture_date != "",
                    func.substr(Media.capture_date, 1, 10) <= clean_date_to[:10],
                )
            )

        # Plain-word search across all relevant recorded indexed metadata & tag fields
        if search and search.strip():
            tokens = [t.strip() for t in re.split(r"\s+", search.strip()) if t.strip()][:12]
            token_clauses = []
            for tok in tokens:
                st = f"%{cls._escape_like(tok.lower())}%"
                # Subquery for human-verified and AI-suggested (pending) tags — preserves distinct statuses, never duplicates media rows
                tag_matches = (
                    db.query(MediaTag.media_id)
                    .filter(
                        and_(
                            MediaTag.tag_name.ilike(st, escape="\\"),
                            or_(
                                MediaTag.verification_status.in_(["verified", "approved"]),
                                and_(
                                    MediaTag.tag_source == "ai",
                                    MediaTag.verification_status == "pending",
                                ),
                            ),
                        )
                    )
                    .subquery()
                )
                field_ors = [
                    Media.file_name.ilike(st, escape="\\"),
                    Media.description.ilike(st, escape="\\"),
                    Media.species_common.ilike(st, escape="\\"),
                    Media.species_scientific.ilike(st, escape="\\"),
                    Media.location.ilike(st, escape="\\"),
                    Media.photographer.ilike(st, escape="\\"),
                    Media.programme.ilike(st, escape="\\"),
                    func.coalesce(cast(Media.keywords, Text), "").ilike(st, escape="\\"),
                    Media.id.in_(tag_matches.select()),
                ]
                if tok.lower() not in ("name", "confidence") and not tok.replace(".", "", 1).isdigit():
                    field_ors.append(func.coalesce(cast(Media.ai_categories, Text), "").ilike(st, escape="\\"))
                token_clauses.append(or_(*field_ors))

            if token_clauses:
                query = query.filter(and_(*token_clauses))

        # Total count
        total = query.count()

        # Sorting
        if sort_by == "newest_capture":
            query = query.order_by(desc(Media.capture_date))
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

        # Pagination
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()

        return {
            "items": [cls.serialize_media_item(m) for m in items],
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
        # Validate unique drive_file_id
        existing = db.query(Media).filter(Media.drive_file_id == data["drive_file_id"]).first()
        if existing:
            raise DuplicateResourceException("Media", "drive_file_id", data["drive_file_id"])

        try:
            payload = RightsPolicyService.normalize_create_payload(dict(data), user)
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
            if media.usage_rights_status == "cleared":
                db.add(
                    ActivityLog(
                        user_id=user.id,
                        user_name=user.full_name,
                        user_role=user.role.capitalize(),
                        action="rights_cleared",
                        action_label="Verified & Cleared Image Usage Rights",
                        entity_type="media",
                        entity_id=media.id,
                        entity_title=media.file_name,
                        details="Rights status initialized and verified as 'cleared'.",
                        audit_metadata={
                            "previous_status": None,
                            "new_status": "cleared",
                            "reason": "Initial verified clearance upon creation",
                        },
                    )
                )
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_media_item(media)

    @classmethod
    def update_media(cls, db: Session, media_id: str, updates: Dict[str, Any], user: User) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)

        if updates.get("review_status") == "verified" and not RightsPolicyService.is_rights_reviewer(user):
            raise PermissionDeniedException(
                "approve human content review status (requires reviewer or admin role)"
            )

        rights_updates = {k: updates[k] for k in PROTECTED_RIGHTS_FIELDS if k in updates}
        if "photographer" in updates:
            rights_updates["photographer"] = updates["photographer"]
        rights_reason = updates.get("rights_change_reason")

        try:
            # Apply non-rights metadata fields
            changed_fields = []
            for key, value in updates.items():
                if key in PROTECTED_RIGHTS_FIELDS or key == "rights_change_reason":
                    continue
                if value is not None and hasattr(media, key):
                    setattr(media, key, value)
                    changed_fields.append(key)

            # Apply rights metadata/status changes through unified policy & audit service
            rights_changed = RightsPolicyService.update_rights_fields(
                db=db,
                media=media,
                updates=rights_updates,
                user=user,
                reason=rights_reason,
                strict_reviewer_only=False,
            )

            # Revoke external-use approval if human content review moves back to non-verified
            if media.review_status != "verified" and media.external_use_status == "approved":
                current_rights_status = RightsPolicyService.resolve_rights_state(media)["usage_rights_status"]
                media.external_use_status = "not_approved"
                media.external_use_approved_by = None
                media.external_use_approved_at = None
                db.add(
                    ActivityLog(
                        user_id=user.id,
                        user_name=user.full_name,
                        user_role=user.role.capitalize(),
                        action="external_use_revoked",
                        action_label="Revoked External-Use Approval",
                        entity_type="media",
                        entity_id=media.id,
                        entity_title=media.file_name,
                        details="External-use status: 'approved' -> 'not_approved'. Reason: Human review status reverted to pending.",
                        audit_metadata={
                            "previous_status": "approved",
                            "new_status": "not_approved",
                            "rights_status": current_rights_status,
                            "reason": "Human review status reverted to pending.",
                        },
                    )
                )

            media.updated_at = datetime.now(timezone.utc)

            if changed_fields or not rights_changed:
                log_details = (
                    f"Updated metadata fields: {', '.join(changed_fields)}."
                    if changed_fields
                    else "Updated media metadata."
                )
                db.add(
                    ActivityLog(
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
                )
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_media_item(media)

    @classmethod
    def update_media_rights(
        cls,
        db: Session,
        media_id: str,
        payload: Dict[str, Any],
        user: User,
    ) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        try:
            RightsPolicyService.update_rights_fields(
                db=db,
                media=media,
                updates=payload,
                user=user,
                reason=payload.get("reason"),
                strict_reviewer_only=True,
            )
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise
        return cls.serialize_media_item(media)

    @classmethod
    def decide_external_use(
        cls,
        db: Session,
        media_id: str,
        approved: bool,
        user: User,
        reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        try:
            RightsPolicyService.set_external_use_decision(
                db=db,
                media=media,
                approved=approved,
                user=user,
                reason=reason,
            )
            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            raise
        return cls.serialize_media_item(media)

    @classmethod
    def get_external_export_bundle(
        cls,
        db: Session,
        media_id: str,
        user: User,
    ) -> Dict[str, Any]:
        media = db.query(Media).options(selectinload(Media.tags)).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        RightsPolicyService.require_external_use_clearance(db, media, require_approved_status=True)
        serialized = cls.serialize_media_item(media)
        return {
            "success": True,
            "media_id": media.id,
            "drive_file_id": media.drive_file_id,
            "file_name": media.file_name,
            "mime_type": media.mime_type,
            "original_url": serialized["original_url"],
            "usage_rights_status": serialized["usage_rights_status"],
            "copyright_holder": serialized["copyright_holder"],
            "usage_license": serialized["usage_license"],
            "credit_requirements": serialized["credit_requirements"],
            "usage_restrictions": serialized["usage_restrictions"],
            "rights_source": serialized["rights_source"],
            "rights_verified_by": serialized["rights_verified_by"],
            "rights_verified_at": serialized["rights_verified_at"],
            "external_use_approved_by": serialized["external_use_approved_by"],
            "external_use_approved_at": serialized["external_use_approved_at"],
            "verified_tags": serialized["verified_tags"],
        }

    @classmethod
    def get_rights_history(
        cls,
        db: Session,
        media_id: str,
        user: User,
    ) -> Dict[str, Any]:
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        items = RightsPolicyService.get_rights_audit_history(db, media.id)
        return {
            "success": True,
            "media_id": media.id,
            "items": items,
            "total": len(items),
        }

    @classmethod
    def delete_media(cls, db: Session, media_id: str, user: User) -> Dict[str, Any]:
        """Removes application index record only, never deleting Google Drive original file."""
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
            "message": f"Media index record '{file_name}' removed successfully. Original Drive file was not modified.",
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
                "source": tag.tag_source,
                "confidence": tag.confidence_score,
                "status": tag.verification_status,
                "reviewed_by": tag.reviewed_by,
                "reviewed_at": tag.reviewed_at.isoformat() if tag.reviewed_at else None,
            }
            if tag.verification_status in ("verified", "approved"):
                verified.append(tag_data)
            elif tag.verification_status == "rejected":
                rejected.append(tag_data)
            else:
                ai_suggested.append(tag_data)

        return {
            "success": True,
            "media_id": media_id,
            "ai_suggested_tags": ai_suggested,
            "verified_tags": verified,
            "rejected_tags": rejected,
        }

    @classmethod
    def get_media_source(
        cls,
        db: Session,
        media_id: str,
        user: Optional[User] = None,
        verify: bool = False,
    ) -> Dict[str, Any]:
        """
        Returns original Google Drive source traceability details for a media record
        and optionally checks read-only accessibility respecting OAuth and API-key isolation.
        """
        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        source_ref = cls.resolve_original_source(media)

        auth_mode = "oauth" if media.drive_connection_id else ("api_key" if source_ref["source_available"] else "none")
        base_payload: Dict[str, Any] = {
            "success": True,
            "media_id": media.id,
            "source_provider": source_ref["source_provider"],
            "drive_file_id": source_ref["drive_file_id"],
            "file_name": media.file_name,
            "mime_type": media.mime_type,
            "parent_folder_id": source_ref["parent_folder_id"],
            "original_url": source_ref["original_url"],
            "url_source": source_ref["url_source"],
            "source_available": source_ref["source_available"],
            "accessibility_status": "reference_only" if source_ref["source_available"] else "missing_reference",
            "status_message": (
                "Original Google Drive source reference is available."
                if source_ref["source_available"]
                else "Original Google Drive file ID or link is missing or invalid for this record."
            ),
            "auth_mode": auth_mode,
            "source_created_at": media.source_created_at.isoformat() if getattr(media, "source_created_at", None) else None,
            "source_modified_at": media.source_modified_at.isoformat() if getattr(media, "source_modified_at", None) else None,
            "last_synced_at": media.last_synced_at.isoformat() if getattr(media, "last_synced_at", None) else None,
        }

        if not verify or not source_ref["source_available"] or not source_ref["drive_file_id"]:
            return base_payload

        verified = cls.verify_drive_file_accessibility(
            db=db,
            drive_file_id=source_ref["drive_file_id"],
            user=user,
            drive_connection_id=media.drive_connection_id,
            existing_parent_folder_id=base_payload["parent_folder_id"],
        )
        base_payload.update(verified)
        return base_payload

    @classmethod
    def verify_drive_file_accessibility(
        cls,
        db: Session,
        drive_file_id: str,
        *,
        user: Optional[User] = None,
        drive_connection_id: Optional[str] = None,
        existing_parent_folder_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Performs non-destructive read-only Drive accessibility verification for a file ID."""
        from app.models.drive_connection import DriveConnection
        from app.services.drive.multiuser_drive_service import MultiUserDriveService

        result: Dict[str, Any] = {}
        try:
            f_meta: Optional[Dict[str, Any]] = None
            if drive_connection_id:
                result["auth_mode"] = "oauth"
                conn = db.query(DriveConnection).filter(DriveConnection.id == drive_connection_id).first()
                target_conn = conn if (conn and user and conn.app_user_id == user.id) else (
                    MultiUserDriveService.get_user_connection(db, user, include_expired=True) if user else None
                )
                if not target_conn or target_conn.connection_status == "disconnected":
                    result["accessibility_status"] = "connection_missing"
                    result["status_message"] = (
                        "No active Google Drive OAuth connection is available for your account to verify this file."
                    )
                    return result
                if target_conn.connection_status == "expired":
                    result["accessibility_status"] = "expired"
                    result["status_message"] = (
                        "Your Google Drive OAuth authorization has expired. Please reconnect your Google Drive account."
                    )
                    return result

                adapter = MultiUserDriveService.get_adapter_for_user(target_conn, db=db)
                f_meta = (
                    adapter.get_file_metadata(drive_file_id, raise_on_error=True)
                    if hasattr(adapter, "service") and getattr(adapter, "service", None) is not None
                    else adapter.get_file_metadata(drive_file_id)
                )
            else:
                result["auth_mode"] = "api_key"
                if not MultiUserDriveService.is_api_key_configured():
                    result["accessibility_status"] = "unavailable"
                    result["status_message"] = (
                        "Google Drive API key is not configured on the backend to verify public file accessibility."
                    )
                    return result
                adapter = MultiUserDriveService.get_api_key_adapter()
                f_meta = adapter.get_file_metadata(drive_file_id, raise_on_error=True)

            if not f_meta or f_meta.get("trashed"):
                result["accessibility_status"] = "not_found"
                result["status_message"] = (
                    "Original file was not found or has been moved to Trash in Google Drive."
                )
                return result

            if f_meta.get("webViewLink") and cls._is_valid_drive_url(f_meta["webViewLink"]):
                result["original_url"] = f_meta["webViewLink"]
                result["url_source"] = "webview_link"
            if f_meta.get("parent_id") and not existing_parent_folder_id:
                result["parent_folder_id"] = f_meta["parent_id"]

            result["accessibility_status"] = "verified"
            result["status_message"] = "Original Google Drive file is accessible and verified (read-only)."
            return result

        except CWSException as exc:
            code_map = {
                "DRIVE_RESOURCE_NOT_FOUND": (
                    "not_found",
                    "Original file was not found in Google Drive (it may have been deleted or trashed).",
                ),
                "DRIVE_PERMISSION_DENIED": (
                    "permission_denied",
                    "Access to the original Google Drive file is denied by Google Drive sharing permissions.",
                ),
                "DRIVE_TOKEN_EXPIRED": (
                    "expired",
                    "Your Google Drive OAuth authorization has expired or was revoked. Please reconnect your account.",
                ),
                "DRIVE_OAUTH_NOT_CONFIGURED": ("unavailable", exc.message),
                "DRIVE_NOT_CONFIGURED": ("unavailable", exc.message),
                "DRIVE_API_KEY_INVALID": ("unavailable", exc.message),
                "DRIVE_QUOTA_EXCEEDED": ("unavailable", exc.message),
                "DRIVE_API_ERROR": ("unavailable", exc.message),
            }
            mapped_status, mapped_msg = code_map.get(exc.error_code, ("unavailable", exc.message))
            result["accessibility_status"] = mapped_status
            result["status_message"] = mapped_msg
            return result

    @staticmethod
    def _normalize_image_mime(raw_content_type: Optional[str], fallback_mime: Optional[str]) -> str:
        clean = (raw_content_type or "").split(";", 1)[0].strip().lower()
        if clean.startswith("image/"):
            return clean
        clean_fallback = (fallback_mime or "").split(";", 1)[0].strip().lower()
        if clean_fallback.startswith("image/"):
            return clean_fallback
        return "image/jpeg"

    @classmethod
    def _fetch_from_drive_adapter(
        cls,
        adapter: Any,
        drive_file_id: str,
        *,
        variant: str = "thumbnail",
        fallback_mime: Optional[str] = None,
    ) -> Optional[Tuple[bytes, str]]:
        """
        Retrieves fresh image bytes for a Google Drive file via:
        1. Fresh live `thumbnailLink` (resized to =s800 for grid thumbnails or =s1600 for detail previews).
        2. Original `thumbnailLink` size if resize suffix fails.
        3. Official Google Drive API v3 `files().get_media()` original image bytes fallback.
        """
        meta = (
            adapter.get_file_metadata(drive_file_id, raise_on_error=True)
            if hasattr(adapter, "service") and getattr(adapter, "service", None) is not None
            else adapter.get_file_metadata(drive_file_id)
        )
        if not meta or meta.get("trashed"):
            raise CWSException(
                status_code=404,
                message="Original image was not found or was moved to Trash in Google Drive.",
                error_code="DRIVE_RESOURCE_NOT_FOUND",
            )

        thumb_link = (meta.get("thumbnailLink") or "").strip()
        if thumb_link:
            target_suffix = "=s800" if variant == "thumbnail" else "=s1600"
            resized = re.sub(r"=s\d+$", target_suffix, thumb_link)
            candidates = [resized] if resized != thumb_link else []
            candidates.append(thumb_link)
            for candidate_url in candidates:
                try:
                    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                        resp = client.get(candidate_url)
                    ct = (resp.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
                    if resp.status_code == 200 and resp.content and ct.startswith("image/"):
                        return resp.content, cls._normalize_image_mime(ct, meta.get("mimeType") or fallback_mime)
                except Exception:
                    continue

        if hasattr(adapter, "download_file_bytes"):
            downloaded = adapter.download_file_bytes(drive_file_id)
            if downloaded and downloaded.get("bytes"):
                return (
                    downloaded["bytes"],
                    cls._normalize_image_mime(downloaded.get("mime_type"), fallback_mime),
                )

        return None

    @classmethod
    def fetch_media_image_content(
        cls,
        db: Session,
        media_id: str,
        *,
        user: Optional[User] = None,
        variant: str = "thumbnail",
    ) -> Tuple[bytes, str]:
        """
        Resolves and streams authentic image bytes for an indexed media record:
        - Enforces Firebase authentication and MediaService per-user access isolation.
        - Refreshes active Google Drive OAuth tokens cleanly and resolves fresh Drive URLs/bytes
          so expired stored `lh3.googleusercontent.com/drive-storage/...` thumbnailLinks self-heal.
        - Falls back cleanly to Google Drive API Key for publicly shared files even if an old OAuth
          connection is expired or unavailable.
        - Never substitutes mock or Unsplash fallback images when resolution fails.
        """
        from app.models.drive_connection import DriveConnection
        from app.services.drive.multiuser_drive_service import MultiUserDriveService

        media = db.query(Media).filter(Media.id == media_id).first()
        if not media:
            raise NotFoundException(resource="Media record", identifier=media_id)

        cls.ensure_media_access(media, user)
        source_ref = cls.resolve_original_source(media)
        drive_file_id = source_ref.get("drive_file_id")
        oauth_failure: Optional[CWSException] = None
        api_key_failure: Optional[CWSException] = None

        # 1. Try active Google Drive OAuth connection (owner's connection or current user's connection)
        if drive_file_id and source_ref.get("source_provider") == "google_drive":
            candidate_conn: Optional[DriveConnection] = None
            if media.drive_connection_id:
                candidate_conn = (
                    db.query(DriveConnection)
                    .filter(DriveConnection.id == media.drive_connection_id)
                    .first()
                )
            elif user:
                candidate_conn = MultiUserDriveService.get_user_connection(db, user, include_expired=True)

            if candidate_conn:
                if candidate_conn.connection_status == "active":
                    try:
                        adapter = MultiUserDriveService.get_adapter_for_user(candidate_conn, db=db)
                        fetched = cls._fetch_from_drive_adapter(
                            adapter,
                            drive_file_id,
                            variant=variant,
                            fallback_mime=media.mime_type,
                        )
                        if fetched:
                            return fetched
                    except CWSException as exc:
                        oauth_failure = exc
                    except Exception as exc:
                        logging.getLogger("cws.media").warning(
                            "OAuth Drive preview fetch failed for %s: %s", media.id, type(exc).__name__
                        )
                elif candidate_conn.connection_status == "expired":
                    oauth_failure = CWSException(
                        status_code=401,
                        message="Google Drive authorization has expired. Please reconnect your Google Drive account to view private image previews.",
                        error_code="DRIVE_TOKEN_EXPIRED",
                    )

            # 2. Try Google Drive API v3 key (works for publicly accessible Drive files even when OAuth is expired)
            if MultiUserDriveService.is_api_key_configured():
                try:
                    api_adapter = MultiUserDriveService.get_api_key_adapter()
                    fetched = cls._fetch_from_drive_adapter(
                        api_adapter,
                        drive_file_id,
                        variant=variant,
                        fallback_mime=media.mime_type,
                    )
                    if fetched:
                        return fetched
                except CWSException as exc:
                    api_key_failure = exc
                except Exception as exc:
                    logging.getLogger("cws.media").warning(
                        "Public Drive API preview fetch failed for %s: %s", media.id, type(exc).__name__
                    )

        # 3. Direct non-expired stored URL fallback (for non-Drive HTTPS assets / non-expired links)
        raw_candidates = (
            [media.preview_url, media.thumbnail_url]
            if variant == "preview"
            else [media.thumbnail_url, media.preview_url]
        )
        for direct_url in raw_candidates:
            clean_url = (direct_url or "").strip()
            if not clean_url or not clean_url.startswith(("http://", "https://")):
                continue
            lower_url = clean_url.lower()
            if "example.invalid" in lower_url or "drive.google.com/file/" in lower_url:
                continue
            try:
                with httpx.Client(timeout=12.0, follow_redirects=True) as client:
                    resp = client.get(clean_url)
                ct = (resp.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
                if resp.status_code == 200 and resp.content and ct.startswith("image/"):
                    return resp.content, cls._normalize_image_mime(ct, media.mime_type)
            except Exception:
                continue

        if oauth_failure is not None:
            raise oauth_failure
        if api_key_failure is not None:
            raise api_key_failure

        raise CWSException(
            status_code=404,
            message="Accessible Google Drive image preview could not be retrieved for this record.",
            error_code="MEDIA_PREVIEW_UNAVAILABLE",
        )
