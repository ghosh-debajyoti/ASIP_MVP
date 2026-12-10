from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import (
    CWSException,
    PermissionDeniedException,
    ValidationErrorException,
)
from app.models.activity_log import ActivityLog
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.user import User

CANONICAL_RIGHTS_STATUSES = (
    "cleared",
    "restricted",
    "unclear",
    "unknown",
    "pending_verification",
)

RIGHTS_STATUS_LABELS: Dict[str, str] = {
    "cleared": "Cleared",
    "restricted": "Restricted",
    "unclear": "Unclear",
    "unknown": "Unknown",
    "pending_verification": "Pending Verification",
}

RIGHTS_AUDIT_ACTIONS = (
    "rights_status_changed",
    "rights_cleared",
    "rights_restricted",
    "rights_metadata_updated",
    "external_use_approved",
    "external_use_revoked",
)

PROTECTED_RIGHTS_FIELDS = (
    "usage_rights_status",
    "copyright_holder",
    "usage_license",
    "usage_restrictions",
    "credit_requirements",
    "consent_status",
    "rights_source",
    "rights_notes",
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RightsPolicyService:
    """
    Centralizes CWS SMART ARCHIVE image usage-rights state evaluation,
    provenance validation, external-use gatekeeping, and audit logging.
    """

    @staticmethod
    def is_rights_reviewer(user: Optional[User]) -> bool:
        return bool(user and user.role and user.role.lower() in ("admin", "reviewer"))

    @classmethod
    def resolve_rights_state(cls, media: Media) -> Dict[str, Any]:
        """
        Deterministically resolves effective usage-rights and external-use eligibility
        without ever promoting unverified/unknown/legacy records silently to Cleared.
        """
        raw_status = (getattr(media, "usage_rights_status", None) or "unknown").strip().lower()
        verified_at = getattr(media, "rights_verified_at", None)
        verified_by = getattr(media, "rights_verified_by", None)

        if raw_status == "cleared" and verified_at is not None:
            effective_status = "cleared"
        elif raw_status == "cleared":
            # Never honor an unverified 'cleared' value as cleared
            effective_status = "pending_verification"
        elif raw_status == "known":
            # Legacy 'known' records require explicit reviewer verification
            effective_status = "pending_verification"
        elif raw_status in CANONICAL_RIGHTS_STATUSES:
            effective_status = raw_status
        else:
            effective_status = "unknown"

        is_cleared = effective_status == "cleared" and verified_at is not None
        is_human_verified = getattr(media, "review_status", "pending") == "verified"
        external_use_eligible = bool(is_cleared and is_human_verified)

        stored_external = (getattr(media, "external_use_status", None) or "not_approved").strip().lower()
        if stored_external == "approved" and external_use_eligible:
            effective_external = "approved"
            block_reason = None
        else:
            effective_external = "not_approved" if external_use_eligible else "blocked"
            if effective_status == "restricted":
                block_reason = (
                    "External use is blocked because this image has documented usage restrictions."
                )
            elif effective_status == "unclear":
                block_reason = (
                    "External use is blocked because usage rights are unclear or contradictory."
                )
            elif effective_status == "unknown":
                block_reason = (
                    "External use is blocked because usage rights are unknown or missing."
                )
            elif effective_status == "pending_verification":
                block_reason = (
                    "External use is blocked until usage rights are verified by an authorized reviewer."
                )
            elif not is_human_verified:
                block_reason = (
                    "Usage rights are cleared, but human content verification is still pending before external use can be approved."
                )
            else:
                block_reason = (
                    "Image is eligible for external use and awaiting explicit approval by an authorized reviewer."
                )

        return {
            "usage_rights_status": effective_status,
            "raw_usage_rights_status": raw_status,
            "rights_verified": is_cleared,
            "rights_verified_by": verified_by if is_cleared else None,
            "rights_verified_at": verified_at.isoformat() if (is_cleared and verified_at) else None,
            "external_use_eligible": external_use_eligible,
            "external_use_status": effective_external,
            "external_use_block_reason": block_reason,
            "external_use_approved_by": (
                getattr(media, "external_use_approved_by", None)
                if effective_external == "approved"
                else None
            ),
            "external_use_approved_at": (
                media.external_use_approved_at.isoformat()
                if (effective_external == "approved" and getattr(media, "external_use_approved_at", None))
                else None
            ),
        }

    @classmethod
    def _validate_clearance_provenance(
        cls,
        *,
        usage_license: Optional[str],
        consent_status: Optional[str],
        copyright_holder: Optional[str],
        photographer: Optional[str],
        rights_source: Optional[str],
    ) -> None:
        has_license_or_consent = bool(
            (usage_license and usage_license.strip()) or (consent_status and consent_status.strip())
        )
        has_holder_or_source = bool(
            (copyright_holder and copyright_holder.strip())
            or (rights_source and rights_source.strip())
            or (photographer and photographer.strip())
        )
        if not (has_license_or_consent and has_holder_or_source):
            raise ValidationErrorException(
                "Cannot mark usage rights as Cleared without a documented license or consent and a copyright holder or source of rights information."
            )

    @classmethod
    def normalize_create_payload(cls, data: Dict[str, Any], user: User) -> Dict[str, Any]:
        """
        Normalizes rights fields on initial media creation:
        - Missing rights always default to 'unknown'.
        - Non-reviewers cannot create pre-cleared records (403).
        - Legacy 'known' payloads map safely to 'pending_verification'.
        - Human content review and external-use approval always start non-approved.
        """
        payload = dict(data)
        raw_status = (payload.get("usage_rights_status") or "unknown").strip().lower()
        is_reviewer = cls.is_rights_reviewer(user)

        if raw_status == "cleared":
            if not is_reviewer:
                raise PermissionDeniedException(
                    "mark image usage rights as cleared (requires reviewer or admin role)"
                )
            cls._validate_clearance_provenance(
                usage_license=payload.get("usage_license"),
                consent_status=payload.get("consent_status"),
                copyright_holder=payload.get("copyright_holder"),
                photographer=payload.get("photographer"),
                rights_source=payload.get("rights_source"),
            )
            payload["usage_rights_status"] = "cleared"
            payload["rights_verified_by"] = user.full_name
            payload["rights_verified_by_id"] = user.id
            payload["rights_verified_at"] = utc_now()
        elif raw_status == "known":
            payload["usage_rights_status"] = "pending_verification"
            payload["rights_verified_by"] = None
            payload["rights_verified_by_id"] = None
            payload["rights_verified_at"] = None
        elif raw_status in CANONICAL_RIGHTS_STATUSES:
            payload["usage_rights_status"] = raw_status
            payload["rights_verified_by"] = None
            payload["rights_verified_by_id"] = None
            payload["rights_verified_at"] = None
        else:
            raise ValidationErrorException(f"Unsupported usage_rights_status '{raw_status}'.")

        payload["review_status"] = "pending"
        payload["external_use_status"] = "not_approved"
        payload["external_use_approved_by"] = None
        payload["external_use_approved_at"] = None
        return payload

    @classmethod
    def update_rights_fields(
        cls,
        db: Session,
        media: Media,
        updates: Dict[str, Any],
        user: User,
        reason: Optional[str] = None,
        strict_reviewer_only: bool = False,
    ) -> bool:
        """
        Validates role permissions, applies rights transitions/metadata updates,
        auto-revokes external use when rights are no longer cleared, and writes an AuditLog entry.
        Returns True if any rights field was modified.
        """
        touched_keys = [k for k in PROTECTED_RIGHTS_FIELDS if k in updates and updates[k] is not None]
        if not touched_keys and reason is None:
            return False

        is_reviewer = cls.is_rights_reviewer(user)
        if strict_reviewer_only and not is_reviewer:
            raise PermissionDeniedException(
                "verify or change protected image usage rights (requires reviewer or admin role)"
            )

        prev_state = cls.resolve_rights_state(media)
        previous_status = prev_state["usage_rights_status"]

        if not is_reviewer:
            if user.role.lower() != "editor":
                raise PermissionDeniedException("modify usage rights metadata")
            if previous_status in ("restricted", "cleared"):
                raise PermissionDeniedException(
                    f"modify rights information on '{previous_status}' media (requires reviewer or admin role)"
                )

        requested_raw = updates.get("usage_rights_status")
        if requested_raw is not None:
            req_clean = requested_raw.strip().lower()
            if req_clean == "cleared" and not is_reviewer:
                raise PermissionDeniedException(
                    "mark image usage rights as cleared (requires reviewer or admin role)"
                )
            if req_clean == "known":
                req_clean = "pending_verification"
            if req_clean not in CANONICAL_RIGHTS_STATUSES:
                raise ValidationErrorException(f"Unsupported usage_rights_status '{requested_raw}'.")
            new_status = req_clean
        else:
            new_status = previous_status

        merged_license = updates.get("usage_license") if "usage_license" in updates else media.usage_license
        merged_consent = updates.get("consent_status") if "consent_status" in updates else media.consent_status
        merged_holder = updates.get("copyright_holder") if "copyright_holder" in updates else media.copyright_holder
        merged_photographer = updates.get("photographer") if "photographer" in updates else media.photographer
        merged_source = updates.get("rights_source") if "rights_source" in updates else media.rights_source

        if new_status == "cleared":
            cls._validate_clearance_provenance(
                usage_license=merged_license,
                consent_status=merged_consent,
                copyright_holder=merged_holder,
                photographer=merged_photographer,
                rights_source=merged_source,
            )

        now = utc_now()
        for field in (
            "copyright_holder",
            "usage_license",
            "usage_restrictions",
            "credit_requirements",
            "consent_status",
            "rights_source",
            "rights_notes",
        ):
            if field in updates and updates[field] is not None:
                val = updates[field].strip() if isinstance(updates[field], str) else updates[field]
                setattr(media, field, val if val != "" else None)

        external_revoked = False
        if new_status != previous_status or requested_raw is not None or strict_reviewer_only:
            media.usage_rights_status = new_status
            if new_status == "cleared":
                media.rights_verified_by = user.full_name
                media.rights_verified_by_id = user.id
                media.rights_verified_at = now
            else:
                media.rights_verified_by = None
                media.rights_verified_by_id = None
                media.rights_verified_at = None
                if media.external_use_status == "approved":
                    external_revoked = True
                media.external_use_status = "not_approved"
                media.external_use_approved_by = None
                media.external_use_approved_at = None

        media.updated_at = now

        reason_clean = reason.strip() if isinstance(reason, str) and reason.strip() else None
        if new_status == "cleared":
            action = "rights_cleared"
            action_label = "Verified & Cleared Image Usage Rights"
        elif new_status == "restricted":
            action = "rights_restricted"
            action_label = "Marked Image Usage Rights as Restricted"
        elif new_status != previous_status:
            action = "rights_status_changed"
            action_label = "Updated Image Usage Rights Status"
        else:
            action = "rights_metadata_updated"
            action_label = "Updated Image Usage Rights Metadata"

        details_parts = [
            f"Rights status: '{previous_status}' -> '{new_status}'.",
        ]
        if reason_clean:
            details_parts.append(f"Reason: {reason_clean}")
        if external_revoked:
            details_parts.append("Existing external-use approval was automatically revoked.")

        db.add(
            ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action=action,
                action_label=action_label,
                entity_type="media",
                entity_id=media.id,
                entity_title=media.file_name,
                details=" ".join(details_parts),
                audit_metadata={
                    "previous_status": previous_status,
                    "new_status": new_status,
                    "reason": reason_clean,
                    "fields_changed": touched_keys,
                    "external_use_revoked": external_revoked,
                },
            )
        )
        return True

    @classmethod
    def require_external_use_clearance(
        cls,
        db: Session,
        media: Media,
        require_approved_status: bool = False,
    ) -> Dict[str, Any]:
        """
        Reusable backend enforcement guard for any external-use approval, export,
        publication, or external distribution workflow.
        Blocks all non-cleared or human-unverified media assets with HTTP 422.
        """
        state = cls.resolve_rights_state(media)
        if not state["rights_verified"] or state["usage_rights_status"] != "cleared":
            raise CWSException(
                status_code=422,
                message=state["external_use_block_reason"]
                or "External use is blocked until usage rights are verified and cleared.",
                error_code="EXTERNAL_USE_BLOCKED",
            )

        if media.review_status != "verified":
            raise CWSException(
                status_code=422,
                message="External use is blocked: cleared images must still pass human content review and tag verification.",
                error_code="EXTERNAL_USE_BLOCKED",
            )

        pending_tag_count = (
            db.query(MediaTag)
            .filter(MediaTag.media_id == media.id, MediaTag.verification_status == "pending")
            .count()
        )
        if pending_tag_count > 0:
            raise CWSException(
                status_code=422,
                message="External use is blocked: pending AI tag suggestions must be reviewed by a human first.",
                error_code="EXTERNAL_USE_BLOCKED",
            )

        if require_approved_status and state["external_use_status"] != "approved":
            raise CWSException(
                status_code=422,
                message="External distribution is blocked: explicit external-use approval from an authorized reviewer or admin is required.",
                error_code="EXTERNAL_USE_BLOCKED",
            )

        return state

    @classmethod
    def set_external_use_decision(
        cls,
        db: Session,
        media: Media,
        approved: bool,
        user: User,
        reason: Optional[str] = None,
    ) -> None:
        if not cls.is_rights_reviewer(user):
            raise PermissionDeniedException(
                "approve or revoke external-use clearance (requires reviewer or admin role)"
            )

        prev_state = cls.resolve_rights_state(media)
        prev_ext = prev_state["external_use_status"]
        now = utc_now()

        if approved:
            cls.require_external_use_clearance(db, media, require_approved_status=False)
            media.external_use_status = "approved"
            media.external_use_approved_by = user.full_name
            media.external_use_approved_at = now
            action = "external_use_approved"
            action_label = "Approved Image for External Use"
            new_ext = "approved"
        else:
            media.external_use_status = "not_approved"
            media.external_use_approved_by = None
            media.external_use_approved_at = None
            action = "external_use_revoked"
            action_label = "Revoked External-Use Approval"
            new_ext = "not_approved"

        media.updated_at = now
        reason_clean = reason.strip() if isinstance(reason, str) and reason.strip() else None
        detail_msg = f"External-use status: '{prev_ext}' -> '{new_ext}'."
        if reason_clean:
            detail_msg += f" Reason: {reason_clean}"

        db.add(
            ActivityLog(
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action=action,
                action_label=action_label,
                entity_type="media",
                entity_id=media.id,
                entity_title=media.file_name,
                details=detail_msg,
                audit_metadata={
                    "previous_status": prev_ext,
                    "new_status": new_ext,
                    "rights_status": prev_state["usage_rights_status"],
                    "reason": reason_clean,
                },
            )
        )

    @classmethod
    def get_rights_audit_history(cls, db: Session, media_id: str) -> List[Dict[str, Any]]:
        logs = (
            db.query(ActivityLog)
            .filter(
                ActivityLog.entity_id == media_id,
                ActivityLog.action.in_(RIGHTS_AUDIT_ACTIONS),
            )
            .order_by(ActivityLog.created_at.desc())
            .all()
        )
        history: List[Dict[str, Any]] = []
        for entry in logs:
            meta = entry.audit_metadata if isinstance(entry.audit_metadata, dict) else {}
            history.append(
                {
                    "id": entry.id,
                    "action": entry.action,
                    "action_label": entry.action_label,
                    "changed_by": entry.user_name,
                    "changed_by_role": entry.user_role,
                    "previous_status": meta.get("previous_status"),
                    "new_status": meta.get("new_status"),
                    "reason": meta.get("reason"),
                    "timestamp": entry.created_at.isoformat() if entry.created_at else "",
                    "details": entry.details,
                }
            )
        return history
