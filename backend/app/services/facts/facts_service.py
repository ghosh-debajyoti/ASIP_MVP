import re
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import or_, and_, desc, asc, func
from sqlalchemy.orm import Session, selectinload
from app.models.fact import Fact
from app.models.fact_version import FactVersion
from app.models.media import Media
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
    def normalize_approval_status(raw_status: Optional[str]) -> str:
        """
        Distinguishes explicit approval states conservatively:
        only 'approved' is permitted for factual answering; missing/unrecognized values -> 'unknown'.
        """
        clean = (raw_status or "").strip().lower()
        if clean == "approved":
            return "approved"
        if clean == "pending":
            return "pending"
        if clean == "outdated":
            return "outdated"
        if clean in ("unapproved", "rejected"):
            return "unapproved"
        return "unknown"

    @staticmethod
    def apply_access_scope(query, db: Session, user: Optional[User]):
        """
        Restricts facts backed by private/unshared Drive records so unauthorized users
        cannot inspect or query restricted source documents.
        """
        if user and user.role.lower() != "admin":
            restricted_drive_ids = (
                db.query(Media.drive_file_id)
                .filter(
                    and_(
                        Media.is_shared == False,
                        Media.owner_user_id.isnot(None),
                        Media.owner_user_id != user.id,
                    )
                )
                .subquery()
            )
            query = query.filter(
                or_(
                    Fact.source_drive_file_id.is_(None),
                    Fact.source_drive_file_id == "",
                    ~Fact.source_drive_file_id.in_(restricted_drive_ids.select()),
                )
            )
        return query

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
            "approval_status": FactsService.normalize_approval_status(fact.approval_status),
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
        query = cls.apply_access_scope(query, db, user)

        # Viewers are strictly scoped to approved facts only
        is_viewer = user and user.role.lower() == "viewer"
        if is_viewer:
            query = query.filter(Fact.approval_status == "approved")
        elif approval_status and approval_status.lower() != "all":
            clean_status = approval_status.strip().lower()
            if clean_status == "unknown":
                query = query.filter(
                    or_(
                        Fact.approval_status == "unknown",
                        Fact.approval_status.is_(None),
                        ~Fact.approval_status.in_(
                            ["approved", "pending", "outdated", "unapproved", "rejected"]
                        ),
                    )
                )
            elif clean_status in ("unapproved", "rejected"):
                query = query.filter(Fact.approval_status.in_(["unapproved", "rejected"]))
            else:
                query = query.filter(Fact.approval_status == clean_status)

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
                    Fact.supporting_excerpt.ilike(st),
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
    def get_source_documents(
        cls,
        db: Session,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Groups accessible facts by their source document and approval state so users
        can inspect and select approved source documents while unapproved ones remain excluded.
        """
        query = db.query(Fact)
        query = cls.apply_access_scope(query, db, user)
        if user and user.role.lower() == "viewer":
            query = query.filter(Fact.approval_status == "approved")

        facts = query.order_by(desc(Fact.updated_at)).all()
        drive_ids = {
            (f.source_drive_file_id or "").strip()
            for f in facts
            if (f.source_drive_file_id or "").strip()
        }
        restricted_map: Dict[str, bool] = {}
        if drive_ids:
            for med in db.query(Media.drive_file_id, Media.is_shared).filter(Media.drive_file_id.in_(drive_ids)).all():
                restricted_map[med.drive_file_id] = not bool(med.is_shared)

        grouped: Dict[str, Dict[str, Any]] = {}
        for fact in facts:
            norm_status = cls.normalize_approval_status(fact.approval_status)
            doc_name = (fact.source_document_name or "").strip() or fact.title
            fid = (fact.source_drive_file_id or "").strip() or None
            key = f"{doc_name.lower()}::{norm_status}::{(fid or '').lower()}"
            src_ref = MediaService.resolve_fact_source_reference(
                source_url=fact.source_url,
                drive_file_id=fid,
            )
            pub_date = (getattr(fact, "source_published_at", None) or "").strip() or None
            mod_iso = fact.source_modified_at.isoformat() if getattr(fact, "source_modified_at", None) else None
            idx_iso = fact.source_indexed_at.isoformat() if getattr(fact, "source_indexed_at", None) else None
            ing_iso = fact.created_at.isoformat() if fact.created_at else None
            excerpt = (getattr(fact, "supporting_excerpt", None) or "").strip() or fact.fact_value

            if key not in grouped:
                attribution_parts = [doc_name]
                if fact.reporting_period:
                    attribution_parts.append(fact.reporting_period)
                if fact.approved_by:
                    attribution_parts.append(f"Approved by {fact.approved_by}")
                elif fact.created_by:
                    attribution_parts.append(f"Submitted by {fact.created_by}")

                grouped[key] = {
                    "document_key": key,
                    "document_id": fid or fact.id,
                    "source_document_name": doc_name,
                    "source_drive_file_id": fid,
                    "original_url": src_ref["original_url"],
                    "source_available": src_ref["source_available"],
                    "display_url": src_ref["display_url"],
                    "indexing_status": "indexed",
                    "approval_status": norm_status,
                    "usable_for_answers": norm_status == "approved",
                    "restricted_access": bool(fid and restricted_map.get(fid, False)),
                    "source_attribution": " · ".join(attribution_parts),
                    "fact_count": 0,
                    "fact_ids": [],
                    "categories": [],
                    "reporting_periods": [],
                    "source_published_at": pub_date,
                    "display_publication_date": pub_date if pub_date else "Date unavailable",
                    "source_modified_at": mod_iso,
                    "display_modified_date": mod_iso.split("T", 1)[0] if mod_iso else "Date unavailable",
                    "source_indexed_at": idx_iso,
                    "archive_ingested_at": ing_iso,
                    "approved_by": fact.approved_by,
                    "approved_at": fact.approved_at.isoformat() if fact.approved_at else None,
                    "sample_excerpts": [],
                }

            entry = grouped[key]
            entry["fact_count"] += 1
            entry["fact_ids"].append(fact.id)
            if fact.category and fact.category not in entry["categories"]:
                entry["categories"].append(fact.category)
            if fact.reporting_period and fact.reporting_period not in entry["reporting_periods"]:
                entry["reporting_periods"].append(fact.reporting_period)
            if excerpt and excerpt not in entry["sample_excerpts"] and len(entry["sample_excerpts"]) < 3:
                entry["sample_excerpts"].append(excerpt)
            if not entry["original_url"] and src_ref["original_url"]:
                entry["original_url"] = src_ref["original_url"]
                entry["source_available"] = src_ref["source_available"]
                entry["display_url"] = src_ref["display_url"]
            if not entry["source_published_at"] and pub_date:
                entry["source_published_at"] = pub_date
                entry["display_publication_date"] = pub_date

        docs = list(grouped.values())
        docs.sort(key=lambda d: (0 if d["usable_for_answers"] else 1, d["source_document_name"].lower()))
        approved_count = sum(1 for d in docs if d["usable_for_answers"])
        status_breakdown = {
            "approved": 0,
            "pending": 0,
            "outdated": 0,
            "unapproved": 0,
            "unknown": 0,
        }
        for d in docs:
            st = d["approval_status"]
            status_breakdown[st if st in status_breakdown else "unknown"] += 1

        return {
            "success": True,
            "documents": docs,
            "approved_count": approved_count,
            "excluded_count": len(docs) - approved_count,
            "status_breakdown": status_breakdown,
        }

    @classmethod
    def extract_and_index_facts_from_text(
        cls,
        db: Session,
        data: Dict[str, Any],
        user: User,
    ) -> Dict[str, Any]:
        """
        Deterministically extracts grounded factual statements and exact verbatim
        supporting excerpts from a submitted document passage. Never fabricates dates,
        links, or facts, skips duplicate already-indexed facts for the same source,
        and always indexes new records in Pending review status.
        """
        raw_text = (data.get("document_text") or "").strip()
        if len(raw_text) < 10:
            raise ValidationErrorException("Document text must contain at least 10 characters for extraction.")

        clean_doc_name = (data.get("source_document_name") or "").strip()
        clean_drive_id = (data.get("source_drive_file_id") or "").strip() or None

        existing_query = db.query(Fact).filter(
            func.lower(Fact.source_document_name) == clean_doc_name.lower()
        )
        if clean_drive_id:
            existing_query = db.query(Fact).filter(
                or_(
                    func.lower(Fact.source_document_name) == clean_doc_name.lower(),
                    Fact.source_drive_file_id == clean_drive_id,
                )
            )
        existing_norm = set()
        for ef in existing_query.all():
            for txt in (ef.fact_value, getattr(ef, "supporting_excerpt", None)):
                clean_existing = re.sub(r"\s+", " ", txt or "").strip().lower()
                if clean_existing:
                    existing_norm.add(clean_existing)

        raw_sentences = [
            re.sub(r"\s+", " ", seg).strip()
            for seg in re.split(r"(?<=[.!?])\s+|\n+", raw_text)
        ]
        candidates: List[str] = []
        seen = set()
        skipped_duplicates = 0
        max_candidates = int(data.get("max_candidates") or 5)
        for sent in raw_sentences:
            if len(sent) < 20:
                continue
            low = sent.lower()
            if low in seen:
                continue
            seen.add(low)
            if low in existing_norm:
                skipped_duplicates += 1
                continue
            candidates.append(sent)
            if len(candidates) >= max_candidates:
                break

        if not candidates and skipped_duplicates == 0:
            normalized_full = re.sub(r"\s+", " ", raw_text).strip()
            if normalized_full.lower() in existing_norm:
                skipped_duplicates += 1
            else:
                candidates = [normalized_full]

        if not candidates:
            return {
                "success": True,
                "extracted_count": 0,
                "skipped_duplicates": skipped_duplicates,
                "items": [],
            }

        now = datetime.now(timezone.utc)
        pub_date = (data.get("source_published_at") or "").strip() or None
        mod_dt = _parse_optional_iso_datetime(data.get("source_modified_at"))
        source_url = (data.get("source_url") or "").strip() or "unavailable"
        created_facts: List[Fact] = []

        try:
            for sentence in candidates:
                clean_title = sentence[:72].rstrip(" ,;:") + ("..." if len(sentence) > 72 else "")
                fact = Fact(
                    title=clean_title,
                    fact_value=sentence,
                    description=f"Extracted verbatim excerpt from {clean_doc_name}.",
                    category=data["category"],
                    reporting_period=data["reporting_period"],
                    source_document_name=clean_doc_name,
                    source_drive_file_id=clean_drive_id,
                    source_url=source_url,
                    source_published_at=pub_date,
                    source_modified_at=mod_dt,
                    source_indexed_at=now,
                    supporting_excerpt=sentence,
                    approval_status="pending",
                    created_by=user.full_name,
                )
                db.add(fact)
                created_facts.append(fact)

            db.flush()
            if created_facts:
                db.add(
                    ActivityLog(
                        user_id=user.id,
                        user_name=user.full_name,
                        user_role=user.role.capitalize(),
                        action="fact_extracted",
                        action_label="Extracted pending facts from source document",
                        entity_type="fact",
                        entity_id=created_facts[0].id,
                        entity_title=clean_doc_name,
                        details=(
                            f"Extracted {len(created_facts)} sourced statement(s) in pending status from "
                            f"'{clean_doc_name}' ({skipped_duplicates} duplicate(s) skipped)."
                        ),
                    )
                )
            db.commit()
            for fact in created_facts:
                db.refresh(fact)
        except Exception:
            db.rollback()
            raise

        return {
            "success": True,
            "extracted_count": len(created_facts),
            "skipped_duplicates": skipped_duplicates,
            "items": [cls.serialize_fact(f) for f in created_facts],
        }

    @classmethod
    def get_fact_by_id(cls, db: Session, fact_id: str, user: Optional[User] = None) -> Dict[str, Any]:
        fact = cls.apply_access_scope(
            db.query(Fact).options(selectinload(Fact.versions)).filter(Fact.id == fact_id),
            db,
            user,
        ).first()
        if not fact:
            # Check if record exists but is restricted
            raw_exists = db.query(Fact.id).filter(Fact.id == fact_id).first()
            if raw_exists:
                raise PermissionDeniedException("access facts backed by restricted private sources")
            raise NotFoundException(resource="Institutional Fact", identifier=fact_id)
        if user and user.role.lower() == "viewer" and cls.normalize_approval_status(fact.approval_status) != "approved":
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
