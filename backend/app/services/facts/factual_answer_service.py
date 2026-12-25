import re
from typing import Any, Dict, List, Optional, Set, Tuple
from sqlalchemy.orm import Session, selectinload

from app.models.activity_log import ActivityLog
from app.models.fact import Fact
from app.models.media import Media
from app.models.user import User
from app.services.facts.facts_service import FactsService
from app.services.media.media_service import MediaService
from app.services.media.rights_service import RightsPolicyService

_STOPWORDS: Set[str] = {
    "a", "about", "an", "and", "approved", "are", "archive", "as", "at", "be",
    "by", "can", "confirm", "contain", "contains", "created", "cws", "date",
    "dated", "detail", "details", "did", "do", "document", "documents", "does",
    "evidence", "fact", "facts", "find", "following", "for", "from", "give",
    "had", "has", "have", "how", "in", "info", "information", "is", "it",
    "list", "many", "me", "media", "mention", "mentioned", "mentions", "much",
    "of", "on", "or", "particular", "please", "provide", "provided",
    "publication", "published", "record", "recorded", "records", "regarding",
    "relevant", "report", "reported", "say", "says", "selected", "show",
    "source", "sources", "state", "stated", "states", "stating", "status",
    "subject", "summarize", "summary", "support", "supported", "supporting",
    "tell", "that", "the", "this", "to", "was", "were", "what", "when",
    "where", "which", "who", "why", "with",
}

_DATE_INTENT_REGEX = re.compile(
    r"\b(when|what date|publication date|publish date|published|date of|dated|creation date|release date)\b",
    re.IGNORECASE,
)
_YEAR_REGEX = re.compile(r"\b(19\d{2}|20\d{2})\b")
_NUMBER_REGEX = re.compile(r"\b\d[\d,]*(?:\.\d+)?%?\b")
_NEGATION_WORDS = {"no", "none", "zero", "never", "neither", "declined", "decreased"}
_POSITIVE_CHANGE_WORDS = {"increased", "grew", "rose", "expanded"}


def _normalize_token(tok: str) -> str:
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        return tok[:-1]
    return tok


def _tokenize(text: str) -> Set[str]:
    return {
        _normalize_token(t)
        for t in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(t) > 1 and t not in _STOPWORDS and _normalize_token(t) not in _STOPWORDS
    }


def _extract_years(text: str) -> Set[str]:
    return set(_YEAR_REGEX.findall(text or ""))


def _extract_non_year_numbers(text: str) -> Set[str]:
    years = _extract_years(text)
    nums: Set[str] = set()
    for match in _NUMBER_REGEX.findall(text or ""):
        normalized = match.replace(",", "")
        if normalized not in years:
            nums.add(normalized)
    return nums


def _date_part(raw_iso: Optional[str]) -> Optional[str]:
    if not raw_iso:
        return None
    cleaned = raw_iso.strip()
    if not cleaned:
        return None
    return cleaned.split("T", 1)[0]


class FactualAnswerService:
    """
    Implements Milestone 2 Phases 3, 4, and 5:
    - Evidence-based retrieval across approved archive facts and verified, scoped media.
    - Non-fabricated source attribution and strict publication vs ingestion date separation.
    - Explicit evidence sufficiency evaluation (unknown, insufficient, conflicting, inaccessible).
    """

    FALLBACK_INSUFFICIENT = (
        "I don't have sufficient approved source information to answer this question."
    )

    @classmethod
    def _build_fact_attribution(
        cls,
        db: Session,
        fact: Fact,
        *,
        user: Optional[User],
        verify_sources: bool,
    ) -> Dict[str, Any]:
        src_ref = MediaService.resolve_fact_source_reference(
            source_url=fact.source_url,
            drive_file_id=fact.source_drive_file_id,
        )
        accessibility_status = "reference_only" if src_ref["source_available"] else "missing_reference"
        accessibility_msg = (
            "Original archive source link is present."
            if src_ref["source_available"]
            else "Original source link or Drive reference is missing or invalid."
        )

        # If linked to a Drive file ID backed by a Media record, respect Media access boundaries
        linked_media: Optional[Media] = None
        if src_ref["drive_file_id"]:
            linked_media = db.query(Media).filter(Media.drive_file_id == src_ref["drive_file_id"]).first()

        private_blocked = bool(
            linked_media
            and user
            and user.role.lower() != "admin"
            and not linked_media.is_shared
            and linked_media.owner_user_id
            and linked_media.owner_user_id != user.id
        )
        if private_blocked:
            src_ref = {
                **src_ref,
                "original_url": None,
                "source_available": False,
                "display_url": "Original source unavailable",
            }
            accessibility_status = "permission_denied"
            accessibility_msg = "Access to the referenced underlying Drive document is restricted."
        elif verify_sources and src_ref["source_available"] and src_ref["drive_file_id"] and src_ref["source_provider"] == "google_drive":
            conn_id = linked_media.drive_connection_id if linked_media else None
            live_check = MediaService.verify_drive_file_accessibility(
                db=db,
                drive_file_id=src_ref["drive_file_id"],
                user=user,
                drive_connection_id=conn_id,
            )
            accessibility_status = live_check.get("accessibility_status", accessibility_status)
            accessibility_msg = live_check.get("status_message", accessibility_msg)
            if live_check.get("original_url"):
                src_ref["original_url"] = live_check["original_url"]
                src_ref["display_url"] = live_check["original_url"]
            if accessibility_status in ("not_found", "permission_denied", "expired", "connection_missing"):
                src_ref["source_available"] = False

        pub_date = (getattr(fact, "source_published_at", None) or "").strip() or None
        mod_dt = getattr(fact, "source_modified_at", None)
        idx_dt = getattr(fact, "source_indexed_at", None)
        mod_iso = mod_dt.isoformat() if mod_dt else None
        idx_iso = idx_dt.isoformat() if idx_dt else None
        ingested_iso = fact.created_at.isoformat() if fact.created_at else None

        return {
            "source_id": fact.id,
            "source_type": "approved_fact",
            "approval_status": FactsService.normalize_approval_status(fact.approval_status),
            "title": fact.source_document_name,
            "record_title": fact.title,
            "source_provider": src_ref["source_provider"],
            "drive_file_id": src_ref["drive_file_id"],
            "original_url": src_ref["original_url"],
            "source_available": src_ref["source_available"],
            "display_url": src_ref["display_url"],
            "accessibility_status": accessibility_status,
            "accessibility_message": accessibility_msg,
            "publication_date": pub_date,
            "display_publication_date": pub_date if pub_date else "Date unavailable",
            "source_modified_at": mod_iso,
            "display_modified_date": _date_part(mod_iso) or "Date unavailable",
            "source_indexed_at": idx_iso,
            "archive_ingested_at": ingested_iso,
            "supporting_excerpt": (getattr(fact, "supporting_excerpt", None) or "").strip() or fact.fact_value,
            "reporting_period": fact.reporting_period,
            "approved_by": fact.approved_by,
            "approved_at": fact.approved_at.isoformat() if fact.approved_at else None,
            "usage_rights_status": None,
            "external_use_status": None,
        }

    @classmethod
    def _build_media_attribution(
        cls,
        db: Session,
        media: Media,
        *,
        user: Optional[User],
        verify_sources: bool,
    ) -> Dict[str, Any]:
        src_ref = MediaService.resolve_original_source(media)
        rights_state = RightsPolicyService.resolve_rights_state(media)
        accessibility_status = "reference_only" if src_ref["source_available"] else "missing_reference"
        accessibility_msg = (
            "Original Google Drive source reference is available."
            if src_ref["source_available"]
            else "Original Google Drive source reference is unavailable."
        )

        if verify_sources and src_ref["source_available"] and src_ref["drive_file_id"]:
            live_check = MediaService.verify_drive_file_accessibility(
                db=db,
                drive_file_id=src_ref["drive_file_id"],
                user=user,
                drive_connection_id=media.drive_connection_id,
                existing_parent_folder_id=src_ref["parent_folder_id"],
            )
            accessibility_status = live_check.get("accessibility_status", accessibility_status)
            accessibility_msg = live_check.get("status_message", accessibility_msg)
            if live_check.get("original_url"):
                src_ref["original_url"] = live_check["original_url"]
            if accessibility_status in ("not_found", "permission_denied", "expired", "connection_missing"):
                src_ref["source_available"] = False

        verified_tags = [
            t.tag_name
            for t in (media.tags or [])
            if t.verification_status in ("verified", "approved")
        ]
        pub_raw = (media.capture_date or "").strip() or (
            media.source_created_at.isoformat() if getattr(media, "source_created_at", None) else None
        )
        mod_iso = media.source_modified_at.isoformat() if getattr(media, "source_modified_at", None) else None
        idx_iso = media.last_synced_at.isoformat() if getattr(media, "last_synced_at", None) else None
        ingested_iso = media.created_at.isoformat() if media.created_at else None

        excerpt_parts = [p for p in [media.description, media.species_common, media.location] if p]
        if verified_tags:
            excerpt_parts.append(f"Verified tags: {', '.join(verified_tags)}")

        original_url = src_ref["original_url"] if src_ref["source_available"] else None
        return {
            "source_id": media.id,
            "source_type": "verified_media",
            "approval_status": "verified",
            "title": media.file_name,
            "record_title": media.species_common or media.file_name,
            "source_provider": src_ref["source_provider"],
            "drive_file_id": src_ref["drive_file_id"],
            "original_url": original_url,
            "source_available": bool(original_url),
            "display_url": original_url or "Original source unavailable",
            "accessibility_status": accessibility_status,
            "accessibility_message": accessibility_msg,
            "publication_date": pub_raw,
            "display_publication_date": _date_part(pub_raw) or "Date unavailable",
            "source_modified_at": mod_iso,
            "display_modified_date": _date_part(mod_iso) or "Date unavailable",
            "source_indexed_at": idx_iso,
            "archive_ingested_at": ingested_iso,
            "supporting_excerpt": "; ".join(excerpt_parts) if excerpt_parts else media.file_name,
            "reporting_period": _date_part(pub_raw),
            "approved_by": None,
            "approved_at": None,
            "usage_rights_status": rights_state["usage_rights_status"],
            "external_use_status": rights_state["external_use_status"],
        }

    @staticmethod
    def _evaluate_match(
        query_tokens: Set[str],
        query_years: Set[str],
        candidate_text: str,
        candidate_year_text: str,
    ) -> Tuple[str, int]:
        cand_tokens = _tokenize(candidate_text)
        cand_years = _extract_years(candidate_year_text)
        non_year_query = query_tokens - query_years

        if not non_year_query and not query_years:
            return "none", 0

        if query_years and cand_years and not (query_years & cand_years):
            if non_year_query & cand_tokens:
                return "partial_year_mismatch", len(non_year_query & cand_tokens)
            return "none", 0

        overlap = len(non_year_query & cand_tokens)
        year_overlap = len(query_years & cand_years)

        if non_year_query:
            needed = 1 if len(non_year_query) <= 2 else max(2, (len(non_year_query) + 1) // 2)
            if overlap >= needed and (not query_years or not cand_years or year_overlap > 0):
                return "relevant", overlap + year_overlap
            if overlap >= 1:
                return "weak_partial", overlap
            return "none", 0

        if year_overlap > 0:
            return "relevant", year_overlap
        return "none", 0

    @staticmethod
    def _detect_conflicts(relevant_facts: List[Fact]) -> List[Dict[str, Any]]:
        conflicts: List[Dict[str, Any]] = []
        seen_pairs: Set[Tuple[str, str]] = set()

        for i in range(len(relevant_facts)):
            for j in range(i + 1, len(relevant_facts)):
                f1, f2 = relevant_facts[i], relevant_facts[j]
                pair_key = tuple(sorted((f1.id, f2.id)))
                if pair_key in seen_pairs:
                    continue

                t1 = _tokenize(f"{f1.title} {f1.description or ''}")
                t2 = _tokenize(f"{f2.title} {f2.description or ''}")
                shared_subject = t1 & t2
                v1_tokens = _tokenize(f1.fact_value)
                v2_tokens = _tokenize(f2.fact_value)
                shared_value_terms = v1_tokens & v2_tokens
                title1_tokens = _tokenize(f1.title)
                title2_tokens = _tokenize(f2.title)
                shared_title_terms = title1_tokens & title2_tokens

                if len(shared_subject) < 2 and not (
                    f1.category.lower() == f2.category.lower()
                    and f1.reporting_period.strip().lower() == f2.reporting_period.strip().lower()
                    and len(shared_subject) >= 1
                ):
                    continue

                v1 = (f1.fact_value or "").strip().lower()
                v2 = (f2.fact_value or "").strip().lower()
                if v1 == v2:
                    continue

                n1 = _extract_non_year_numbers(f1.fact_value)
                n2 = _extract_non_year_numbers(f2.fact_value)
                numbers_differ = bool(n1 and n2 and n1 != n2)

                w1 = set(re.findall(r"[a-z]+", v1))
                w2 = set(re.findall(r"[a-z]+", v2))
                polarity_conflict = bool(
                    ((w1 & _NEGATION_WORDS) and not (w2 & _NEGATION_WORDS))
                    or ((w2 & _NEGATION_WORDS) and not (w1 & _NEGATION_WORDS))
                    or ((w1 & _POSITIVE_CHANGE_WORDS) and (w2 & _NEGATION_WORDS))
                    or ((w2 & _POSITIVE_CHANGE_WORDS) and (w1 & _NEGATION_WORDS))
                )

                # Require genuine metric/statement overlap rather than merely sharing a geography/corridor
                same_metric_context = len(shared_value_terms) >= 2 or len(shared_title_terms) >= 3
                same_period = (
                    f1.reporting_period.strip().lower() == f2.reporting_period.strip().lower()
                )
                if same_metric_context and (numbers_differ or polarity_conflict or (same_period and len(shared_subject) >= 2)):
                    seen_pairs.add(pair_key)
                    topic_label = ", ".join(sorted(shared_subject)[:4]) or f1.category
                    conflicts.append({
                        "topic": topic_label,
                        "summary": (
                            f"Approved sources report conflicting values for '{f1.title}' vs '{f2.title}': "
                            f"'{f1.fact_value}' ({f1.reporting_period}) vs '{f2.fact_value}' ({f2.reporting_period})."
                        ),
                        "conflicting_fact_ids": [f1.id, f2.id],
                        "values": [f1.fact_value, f2.fact_value],
                    })

        return conflicts

    @staticmethod
    def _is_source_accessible(attr: Dict[str, Any]) -> bool:
        return bool(
            attr.get("source_available")
            and attr.get("accessibility_status")
            not in ("not_found", "permission_denied", "expired", "connection_missing", "missing_reference")
        )

    @classmethod
    def answer_question(
        cls,
        db: Session,
        question: str,
        user: User,
        *,
        include_verified_media: bool = True,
        verify_sources: bool = False,
        selected_document_names: Optional[List[str]] = None,
        selected_fact_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        clean_q = (question or "").strip()
        query_tokens = _tokenize(clean_q)
        query_years = _extract_years(clean_q)
        asks_for_date = bool(_DATE_INTENT_REGEX.search(clean_q)) and "reporting period" not in clean_q.lower()
        is_viewer = bool(user and user.role and user.role.lower() == "viewer")

        selected_doc_set = {d.strip().lower() for d in (selected_document_names or []) if d and d.strip()}
        selected_id_set = {fid.strip() for fid in (selected_fact_ids or []) if fid and fid.strip()}
        has_doc_selection = bool(selected_doc_set or selected_id_set)

        # 1. Inspect facts strictly by access scope & approval state (never cite unapproved or restricted)
        all_facts = FactsService.apply_access_scope(db.query(Fact), db, user).all()
        if has_doc_selection:
            all_facts = [
                f
                for f in all_facts
                if (f.id in selected_id_set)
                or ((f.source_document_name or "").strip().lower() in selected_doc_set)
            ]

        relevant_approved_facts: List[Tuple[int, Fact]] = []
        weak_or_mismatch_facts: List[Fact] = []
        unapproved_matching_facts: List[Fact] = []

        for fact in all_facts:
            cand_text = " ".join([
                fact.title or "",
                fact.fact_value or "",
                fact.description or "",
                fact.category or "",
                fact.reporting_period or "",
                fact.source_document_name or "",
                getattr(fact, "supporting_excerpt", None) or "",
                getattr(fact, "source_published_at", None) or "",
            ])
            cand_year_text = " ".join([
                fact.reporting_period or "",
                getattr(fact, "source_published_at", None) or "",
                fact.title or "",
                fact.fact_value or "",
            ])
            norm_status = FactsService.normalize_approval_status(fact.approval_status)
            if has_doc_selection and not query_tokens and not query_years:
                kind, score = ("relevant", 1)
            else:
                kind, score = cls._evaluate_match(query_tokens, query_years, cand_text, cand_year_text)
                if kind == "none":
                    continue

            if norm_status == "approved":
                if kind == "relevant":
                    relevant_approved_facts.append((score, fact))
                else:
                    weak_or_mismatch_facts.append(fact)
            elif kind in ("relevant", "weak_partial"):
                unapproved_matching_facts.append(fact)

        relevant_approved_facts.sort(key=lambda pair: pair[0], reverse=True)
        matched_facts = [f for _, f in relevant_approved_facts]

        # 2. Inspect scoped media records (strictly multi-user isolated; skip unselected media when user scoped to specific documents)
        relevant_verified_media: List[Tuple[int, Media]] = []
        unverified_media_hits = 0
        if include_verified_media and not has_doc_selection:
            scoped_media = (
                MediaService.apply_scope_filter(db.query(Media).options(selectinload(Media.tags)), user)
                .all()
            )
            for media in scoped_media:
                verified_tags = [
                    t.tag_name
                    for t in (media.tags or [])
                    if t.verification_status in ("verified", "approved")
                ]
                cand_text = " ".join([
                    media.file_name or "",
                    media.species_common or "",
                    media.species_scientific or "",
                    media.location or "",
                    media.programme or "",
                    media.description or "",
                    " ".join(verified_tags),
                ])
                cand_year_text = " ".join([
                    media.capture_date or "",
                    media.source_created_at.isoformat() if getattr(media, "source_created_at", None) else "",
                ])
                kind, score = cls._evaluate_match(query_tokens, query_years, cand_text, cand_year_text)
                if kind == "relevant":
                    if media.review_status == "verified" and (verified_tags or media.species_common or media.description):
                        relevant_verified_media.append((score, media))
                    else:
                        unverified_media_hits += 1

        relevant_verified_media.sort(key=lambda pair: pair[0], reverse=True)
        matched_media = [m for _, m in relevant_verified_media[:5]]

        # 3. Build source attributions
        fact_sources = [
            cls._build_fact_attribution(db, f, user=user, verify_sources=verify_sources)
            for f in matched_facts
        ]
        media_sources = [
            cls._build_media_attribution(db, m, user=user, verify_sources=verify_sources)
            for m in matched_media
        ]
        all_sources = fact_sources + media_sources

        # 4. Evaluate Conflicts across relevant approved facts
        conflicts = cls._detect_conflicts(matched_facts)
        if conflicts:
            claims = [
                {
                    "claim_id": f"claim-{f.id}",
                    "statement": f.fact_value,
                    "category": f.category,
                    "reporting_period": f.reporting_period,
                    "supporting_excerpt": getattr(f, "supporting_excerpt", None) or f.fact_value,
                    "source_ids": [f.id],
                }
                for f in matched_facts
            ]
            conflict_msg = (
                "Conflicting evidence found across approved archive records. "
                "The archive does not silently choose between conflicting values."
            )
            response = {
                "success": True,
                "question": clean_q,
                "evidence_status": "conflicting_evidence",
                "sufficient_evidence": False,
                "sufficiency_reason": "conflicting_approved_facts",
                "answer_summary": conflict_msg,
                "fallback_message": cls.FALLBACK_INSUFFICIENT,
                "documented_facts": claims,
                "sources": all_sources,
                "conflicts": conflicts,
                "missing_details": ["Human editorial reconciliation is needed to resolve conflicting approved facts."],
                "recommended_evidence": "Reviewer verification reconciling which approved record supersedes the others.",
                "generated_by": "grounded_archive_retrieval",
            }
            cls._record_query_activity(
                db, user, clean_q, response["evidence_status"], len(all_sources), all_sources[0]["source_id"] if all_sources else None
            )
            return response

        # 5. Distinguish inaccessible sources from missing sources
        accessible_fact_sources = [s for s in fact_sources if cls._is_source_accessible(s)]
        inaccessible_sources = [s for s in all_sources if not cls._is_source_accessible(s)]

        if all_sources and not accessible_fact_sources and not [s for s in media_sources if cls._is_source_accessible(s)]:
            inaccessible_reasons = sorted(
                {s.get("accessibility_message") or "Source is unavailable or inaccessible." for s in inaccessible_sources}
            )
            response = {
                "success": True,
                "question": clean_q,
                "evidence_status": "source_inaccessible",
                "sufficient_evidence": False,
                "sufficiency_reason": "source_inaccessible",
                "answer_summary": (
                    "Archive metadata matches your query, but all supporting source documents/files are "
                    "currently missing valid source links or are inaccessible."
                ),
                "fallback_message": (
                    "Supporting archive records point to an inaccessible or unavailable original source. "
                    "I don't have accessible verified evidence to confirm this answer."
                ),
                "documented_facts": [],
                "sources": all_sources,
                "conflicts": [],
                "missing_details": inaccessible_reasons,
                "recommended_evidence": "Restore accessible source permissions or provide a verified archive source URL.",
                "generated_by": "grounded_archive_retrieval",
            }
            cls._record_query_activity(
                db, user, clean_q, response["evidence_status"], len(all_sources), all_sources[0]["source_id"] if all_sources else None
            )
            return response

        # 6. Date-verification requirement (never substitute ingestion dates for publication dates!)
        if asks_for_date and all_sources:
            dated_sources = [s for s in all_sources if s.get("publication_date")]
            if not dated_sources:
                response = {
                    "success": True,
                    "question": clean_q,
                    "evidence_status": "insufficient_evidence",
                    "sufficient_evidence": False,
                    "sufficiency_reason": "missing_publication_date",
                    "answer_summary": (
                        "Matching approved archive records were found, but none contain a verified source "
                        "creation or publication date. Archive ingestion dates are excluded and shown separately."
                    ),
                    "fallback_message": cls.FALLBACK_INSUFFICIENT,
                    "documented_facts": [],
                    "sources": all_sources,
                    "conflicts": [],
                    "missing_details": [
                        "Verified source creation/publication date is unavailable ('Date unavailable')."
                    ],
                    "recommended_evidence": "Update the source record with an explicitly verified document publication date.",
                    "generated_by": "grounded_archive_retrieval",
                }
                cls._record_query_activity(
                    db, user, clean_q, response["evidence_status"], len(all_sources), all_sources[0]["source_id"] if all_sources else None
                )
                return response

        # 7. Supported Evidence Path (Approved facts, or verified media observations without inventing numbers)
        if matched_facts or matched_media:
            claims: List[Dict[str, Any]] = []
            summary_sentences: List[str] = []
            missing_details: List[str] = []

            for f in matched_facts:
                src_attr = next((s for s in fact_sources if s["source_id"] == f.id), None)
                claims.append({
                    "claim_id": f"claim-{f.id}",
                    "statement": f.fact_value,
                    "category": f.category,
                    "reporting_period": f.reporting_period,
                    "supporting_excerpt": getattr(f, "supporting_excerpt", None) or f.fact_value,
                    "source_ids": [f.id],
                })
                date_note = src_attr["display_publication_date"] if src_attr else "Date unavailable"
                summary_sentences.append(
                    f"{f.title}: {f.fact_value} (Source: {f.source_document_name}, {f.reporting_period}; Source date: {date_note})."
                )
                if src_attr and not src_attr["publication_date"]:
                    missing_details.append(
                        f"Publication date is unavailable for '{f.source_document_name}' (shown as Date unavailable)."
                    )
                if src_attr and not src_attr["source_available"]:
                    missing_details.append(
                        f"Original source link is unavailable for '{f.source_document_name}'."
                    )

            for m in matched_media:
                m_attr = next((s for s in media_sources if s["source_id"] == m.id), None)
                verified_tags = [
                    t.tag_name
                    for t in (m.tags or [])
                    if t.verification_status in ("verified", "approved")
                ]
                statement_bits = [p for p in [m.species_common, m.location, m.description] if p]
                if verified_tags:
                    statement_bits.append(f"Verified tags: {', '.join(verified_tags)}")
                statement_text = " — ".join(statement_bits) if statement_bits else f"Verified media record {m.file_name}"
                claims.append({
                    "claim_id": f"claim-{m.id}",
                    "statement": statement_text,
                    "category": "Verified Media",
                    "reporting_period": m_attr["reporting_period"] if m_attr else None,
                    "supporting_excerpt": m_attr["supporting_excerpt"] if m_attr else statement_text,
                    "source_ids": [m.id],
                })
                rights_note = (
                    f" [Rights: {m_attr['usage_rights_status']}, External Use: {m_attr['external_use_status']}]"
                    if m_attr
                    else ""
                )
                summary_sentences.append(f"Verified media '{m.file_name}': {statement_text}.{rights_note}")

            response = {
                "success": True,
                "question": clean_q,
                "evidence_status": "supported",
                "sufficient_evidence": True,
                "sufficiency_reason": None,
                "answer_summary": " ".join(summary_sentences),
                "fallback_message": None,
                "documented_facts": claims,
                "sources": all_sources,
                "conflicts": [],
                "missing_details": missing_details,
                "recommended_evidence": None,
                "generated_by": "grounded_archive_retrieval",
            }
            cls._record_query_activity(
                db, user, clean_q, response["evidence_status"], len(all_sources), all_sources[0]["source_id"] if all_sources else None
            )
            return response

        # 8. Evidence exists but is insufficient (partial/year-mismatch, pending/outdated-only, or unverified AI-only)
        missing_notes: List[str] = []
        reason_code = "no_matching_sources"
        recommended: Optional[str] = "Submit and approve an institutional fact or verify matching archive media with source attribution."

        if weak_or_mismatch_facts:
            reason_code = "partial_or_irrelevant_evidence"
            missing_notes.append(
                "Existing approved records only partially match or cover a different reporting period/subject than requested."
            )
            recommended = "Verify whether an approved source exists for the exact topic and period requested."

        if unverified_media_hits > 0:
            if reason_code == "no_matching_sources":
                reason_code = "only_unverified_ai_or_media"
            missing_notes.append(
                f"{unverified_media_hits} matching media record(s) contain unverified AI suggestions or await human review and cannot be cited as fact."
            )
            recommended = "Complete human verification of matching media tags/metadata or cite an approved institutional fact."

        if unapproved_matching_facts:
            if not is_viewer:
                reason_code = "only_unapproved_evidence"
                missing_notes.append(
                    f"{len(unapproved_matching_facts)} matching institutional fact submission(s) are currently pending review or marked outdated and cannot be cited."
                )
                recommended = "Have an authorized reviewer approve the pending institutional fact before citing it."
            # Never leak hidden pending/outdated details to viewers

        if missing_notes:
            response = {
                "success": True,
                "question": clean_q,
                "evidence_status": "insufficient_evidence",
                "sufficient_evidence": False,
                "sufficiency_reason": reason_code,
                "answer_summary": cls.FALLBACK_INSUFFICIENT,
                "fallback_message": cls.FALLBACK_INSUFFICIENT,
                "documented_facts": [],
                "sources": [],
                "conflicts": [],
                "missing_details": missing_notes,
                "recommended_evidence": recommended,
                "generated_by": "grounded_archive_retrieval",
            }
            cls._record_query_activity(db, user, clean_q, response["evidence_status"], 0)
            return response

        # 9. No matching evidence found at all
        response = {
            "success": True,
            "question": clean_q,
            "evidence_status": "no_evidence_found",
            "sufficient_evidence": False,
            "sufficiency_reason": "no_evidence_found",
            "answer_summary": (
                "No relevant approved archive facts or verified media records were found for this question."
            ),
            "fallback_message": cls.FALLBACK_INSUFFICIENT,
            "documented_facts": [],
            "sources": [],
            "conflicts": [],
            "missing_details": ["No approved institutional fact or human-verified media record matched this query."],
            "recommended_evidence": recommended,
            "generated_by": "grounded_archive_retrieval",
        }
        cls._record_query_activity(db, user, clean_q, response["evidence_status"], 0)
        return response

    @staticmethod
    def _record_query_activity(
        db: Session,
        user: Optional[User],
        question: str,
        evidence_status: str,
        source_count: int,
        primary_source_id: Optional[str] = None,
    ) -> None:
        if not user:
            return
        try:
            clean_preview = question[:110] + ("..." if len(question) > 110 else "")
            db.add(
                ActivityLog(
                    user_id=user.id,
                    user_name=user.full_name,
                    user_role=user.role.capitalize(),
                    action="factual_query",
                    action_label="Queried archive for factual answer",
                    entity_type="fact",
                    entity_id=primary_source_id or "archive_qa",
                    entity_title=clean_preview,
                    details=f"Evidence evaluation status: '{evidence_status}' ({source_count} source(s) referenced).",
                    audit_metadata={
                        "evidence_status": evidence_status,
                        "source_count": source_count,
                    },
                )
            )
            db.commit()
        except Exception:
            db.rollback()
