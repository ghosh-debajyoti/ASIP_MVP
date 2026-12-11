from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import or_, desc, asc
from sqlalchemy.orm import Session, selectinload
from app.models.fact import Fact
from app.models.fact_version import FactVersion
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.core.exceptions import (
    NotFoundException,
    PermissionDeniedException,
    ValidationErrorException,
)
from app.services.media.media_service import MediaService


def _parse_optional_iso_datetime(raw_value: Optional[Any]) -> Optional[datetime]:
    """Parses optional ISO date/datetime input without substituting current/ingestion dates."""
    if raw_value is None:
        return None
    if isinstance(raw_value, datetime):
        return raw_value if raw_value.tzinfo else raw_value.replace(tzinfo=timezone.utc)
    if isinstance(raw_value, str):
        cleaned = raw_value.strip()
        if not cleaned:
            return None
        try:
            parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError as exc:
            raise ValidationErrorException(f"Invalid ISO date/datetime value '{cleaned}': {exc}")
    return None


class FactsService:
    @staticmethod
    def serialize_fact(fact: Fact, include_versions: bool = False) -> Dict[str, Any]:
        versions_data = []
        if include_versions and fact.versions:
            for v in fact.versions:
                versions_data.append({
                    "id": v.id,
                    "fact_id": v.fact_id,
                    "previous_value": v.previous_value,
                    "new_value": v.new_value,
                    "previous_status": v.previous_status,
                    "new_status": v.new_status,
                    "changed_by": v.changed_by,
                    "change_reason": v.change_reason,
                    "created_at": v.created_at.isoformat() if v.created_at else "",
                })

        src_ref = MediaService.resolve_fact_source_reference(
            source_url=fact.source_url,
            drive_file_id=fact.source_drive_file_id,
        )
        raw_pub = (getattr(fact, "source_published_at", None) or "").strip() or None
        raw_mod = getattr(fact, "source_modified_at", None)
        mod_iso = raw_mod.isoformat() if raw_mod else None
        raw_idx = getattr(fact, "source_indexed_at", None)
        idx_iso = raw_idx.isoformat() if raw_idx else None
        ingested_iso = fact.created_at.isoformat() if fact.created_at else None

        return {
            "id": fact.id,
            "title": fact.title,
            "fact_value": fact.fact_value,
            "description": fact.description or "",
            "category": fact.category,
            "reporting_period": fact.reporting_period,
            "source_document_name": fact.source_document_name,
            "source_drive_file_id": fact.source_drive_file_id,
            "source_url": fact.source_url,
            "original_url": src_ref["original_url"],
            "source_available": src_ref["source_available"],
            "display_url": src_ref["display_url"],
            "source_published_at": raw_pub,
            "display_publication_date": raw_pub if raw_pub else "Date unavailable",
            "source_modified_at": mod_iso,
            "display_modified_date": mod_iso.split("T", 1)[0] if mod_iso else "Date unavailable",
            "source_indexed_at": idx_iso,
            "archive_ingested_at": ingested_iso,
            "supporting_excerpt": getattr(fact, "supporting_excerpt", None),
            "approval_status": fact.approval_status,
            "approved_by": fact.approved_by,
            "approved_at": fact.approved_at.isoformat() if fact.approved_at else None,
            "last_reviewed_at": fact.last_reviewed_at.isoformat() if fact.last_reviewed_at else None,
            "created_by": fact.created_by,
            "created_at": ingested_iso or "",
            "updated_at": fact.updated_at.isoformat() if fact.updated_at else "",
            "versions": versions_data if include_versions else None,
        }

    @classmethod
    def get_facts_list(
        cls,
        db: Session,
        search: Optional[str] = None,
        category: Optional[str] = None,
        approval_status: Optional[str] = None,
        reporting_period: Optional[str] = None,
        sort_by: Optional[str] = "recently_updated",
        page: int = 1,
        page_size: int = 20,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        query = db.query(Fact)

        # Viewers are strictly scoped to approved facts only
        is_viewer = user and user.role.lower() == "viewer"
        if is_viewer:
            query = query.filter(Fact.approval_status == "approved")
        elif approval_status and approval_status.lower() != "all":
            query = query.filter(Fact.approval_status == approval_status.lower())

        if category and category.lower() != "all":
            query = query.filter(Fact.category.ilike(category))

        if reporting_period:
            query = query.filter(Fact.reporting_period.ilike(f"%{reporting_period}%"))

        if search and search.strip():
            st = f"%{search.strip().lower()}%"
            query = query.filter(
                or_(
                    Fact.title.ilike(st),
                    Fact.fact_value.ilike(st),
                    Fact.description.ilike(st),
                    Fact.source_document_name.ilike(st),
                    Fact.reporting_period.ilike(st),
                )
            )

        total = query.count()

        # Sorting
        if sort_by == "title_asc":
            query = query.order_by(asc(Fact.title))
        elif sort_by == "period_desc":
            query = query.order_by(desc(Fact.reporting_period))
        else:  # recently_updated
            query = query.order_by(desc(Fact.updated_at))

        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()

        return {
            "items": [cls.serialize_fact(f) for f in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "success": True,
        }

    @classmethod
    def get_fact_by_id(cls, db: Session, fact_id: str, user: Optional[User] = None) -> Dict[str, Any]:
        fact = db.query(Fact).options(selectinload(Fact.versions)).filter(Fact.id == fact_id).first()
        if not fact:
            raise NotFoundException(resource="Institutional Fact", identifier=fact_id)
        if user and user.role.lower() == "viewer" and fact.approval_status != "approved":
            raise PermissionDeniedException("access unapproved or outdated institutional facts")
        return cls.serialize_fact(fact, include_versions=True)

    @classmethod
    def create_fact(cls, db: Session, data: Dict[str, Any], user: User) -> Dict[str, Any]:
        if not data.get("source_document_name") or not data.get("reporting_period"):
            raise ValidationErrorException("Every fact requires an identifiable source document and reporting period.")

        try:
            pub_date = (data.get("source_published_at") or "").strip() or None
            mod_dt = _parse_optional_iso_datetime(data.get("source_modified_at"))
            idx_dt = _parse_optional_iso_datetime(data.get("source_indexed_at"))
            excerpt = (data.get("supporting_excerpt") or "").strip() or None

            fact = Fact(
                title=data["title"],
                fact_value=data["fact_value"],
                description=data.get("description"),
                category=data["category"],
                reporting_period=data["reporting_period"],
                source_document_name=data["source_document_name"],
                source_drive_file_id=data.get("source_drive_file_id"),
                source_url=data["source_url"],
                source_published_at=pub_date,
                source_modified_at=mod_dt,
                source_indexed_at=idx_dt,
                supporting_excerpt=excerpt,
                approval_status="pending",  # Always begins as pending
                created_by=user.full_name,
            )
            db.add(fact)
            db.flush()

            # Record activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="fact_created",
                action_label="Created pending institutional fact",
                entity_type="fact",
                entity_id=fact.id,
                entity_title=fact.title,
                details=f"Submitted fact '{fact.title}' for review with source reference '{fact.source_document_name}'.",
            )
            db.add(log)
            db.commit()
            db.refresh(fact)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_fact(fact, include_versions=True)

    @classmethod
    def update_fact(cls, db: Session, fact_id: str, updates: Dict[str, Any], user: User) -> Dict[str, Any]:
        fact = db.query(Fact).filter(Fact.id == fact_id).first()
        if not fact:
            raise NotFoundException(resource="Institutional Fact", identifier=fact_id)

        change_reason = updates.pop("change_reason", "Fact details modified")

        try:
            # Capture version snapshot before modification
            previous_value = fact.fact_value
            previous_status = fact.approval_status

            # If previously approved, modifying triggers re-review
            reset_status = previous_status == "approved"
            new_status = "pending" if reset_status else previous_status

            for key, value in updates.items():
                if value is None or not hasattr(fact, key):
                    continue
                if key in ("source_modified_at", "source_indexed_at"):
                    setattr(fact, key, _parse_optional_iso_datetime(value))
                elif key == "source_published_at":
                    setattr(fact, key, value.strip() or None if isinstance(value, str) else value)
                else:
                    setattr(fact, key, value)

            if reset_status:
                fact.approval_status = "pending"
                fact.last_reviewed_at = None

            fact.updated_at = datetime.now(timezone.utc)

            # Add version record
            version = FactVersion(
                fact_id=fact.id,
                previous_value=previous_value,
                new_value=fact.fact_value,
                previous_status=previous_status,
                new_status=new_status,
                changed_by=user.full_name,
                change_reason=change_reason + (" (status reset to pending for re-review)" if reset_status else ""),
            )
            db.add(version)

            # Log activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="fact_updated",
                action_label="Updated institutional fact",
                entity_type="fact",
                entity_id=fact.id,
                entity_title=fact.title,
                details=f"Modified fact '{fact.title}'. {change_reason}",
            )
            db.add(log)
            db.commit()
            db.refresh(fact)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_fact(fact, include_versions=True)

    @classmethod
    def approve_fact(cls, db: Session, fact_id: str, reviewer_name: Optional[str], user: User) -> Dict[str, Any]:
        fact = db.query(Fact).filter(Fact.id == fact_id).first()
        if not fact:
            raise NotFoundException(resource="Institutional Fact", identifier=fact_id)

        # Enforce self-approval prevention rule unless user is overarching admin
        if fact.created_by and (fact.created_by.lower() == user.full_name.lower()) and user.role.lower() != "admin":
            raise PermissionDeniedException("Creators are not permitted to sign off on their own submitted facts. A separate reviewer is required.")

        try:
            previous_status = fact.approval_status
            approver = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            fact.approval_status = "approved"
            fact.approved_by = approver
            fact.approved_at = now
            fact.last_reviewed_at = now
            fact.updated_at = now

            # Add version tracking record
            version = FactVersion(
                fact_id=fact.id,
                previous_value=fact.fact_value,
                new_value=fact.fact_value,
                previous_status=previous_status,
                new_status="approved",
                changed_by=approver,
                change_reason=f"Formally verified and approved by {approver}.",
            )
            db.add(version)

            # Log activity
            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="fact_approved",
                action_label="Approved institutional fact",
                entity_type="fact",
                entity_id=fact.id,
                entity_title=fact.title,
                details=f"Verified source documentation '{fact.source_document_name}' and signed off reporting period '{fact.reporting_period}'.",
            )
            db.add(log)
            db.commit()
            db.refresh(fact)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_fact(fact, include_versions=True)

    @classmethod
    def mark_fact_outdated(cls, db: Session, fact_id: str, reviewer_name: Optional[str], reason: Optional[str], user: User) -> Dict[str, Any]:
        fact = db.query(Fact).filter(Fact.id == fact_id).first()
        if not fact:
            raise NotFoundException(resource="Institutional Fact", identifier=fact_id)

        try:
            previous_status = fact.approval_status
            actor = reviewer_name or user.full_name
            now = datetime.now(timezone.utc)

            fact.approval_status = "outdated"
            fact.last_reviewed_at = now
            fact.updated_at = now

            change_note = reason or f"Marked outdated/superseded by {actor}"

            version = FactVersion(
                fact_id=fact.id,
                previous_value=fact.fact_value,
                new_value=fact.fact_value,
                previous_status=previous_status,
                new_status="outdated",
                changed_by=actor,
                change_reason=change_note,
            )
            db.add(version)

            log = ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="fact_marked_outdated",
                action_label="Marked fact as outdated",
                entity_type="fact",
                entity_id=fact.id,
                entity_title=fact.title,
                details=change_note,
            )
            db.add(log)
            db.commit()
            db.refresh(fact)
        except Exception:
            db.rollback()
            raise

        return cls.serialize_fact(fact, include_versions=True)
