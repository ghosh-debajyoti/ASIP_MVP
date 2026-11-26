import logging
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    AccountLinkRequiredException,
    DuplicateResourceException,
    NotFoundException,
    PermissionDeniedException,
    UnauthorizedException,
    ValidationErrorException,
)
from app.core.firebase import revoke_firebase_user_sessions, verify_firebase_identity
from app.models.user import User
from app.models.activity_log import ActivityLog

logger = logging.getLogger(__name__)


class AuthService:
    @staticmethod
    def serialize_user(user: User) -> Dict[str, Any]:
        name_parts = user.full_name.split() if user.full_name else []
        initials = "".join([part[0] for part in name_parts if part][:2]).upper() or "CW"
        return {
            "id": user.id,
            "firebase_uid": user.firebase_uid,
            "name": user.full_name,
            "full_name": user.full_name,
            "email": user.email,
            "email_verified": bool(getattr(user, "email_verified", False)),
            "role": user.role,
            "title": user.title or ("Administrator" if user.role == "admin" else ""),
            "organisation": user.organisation or "Centre for Wildlife Studies (CWS)",
            "profile_image": user.profile_image,
            "avatarInitials": initials,
            "is_active": user.is_active,
            "is_activated": user.is_activated,
            "last_login": user.last_login,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
        }

    @classmethod
    def sync_firebase_user(
        cls,
        db: Session,
        claims: Dict[str, Any],
        update_last_login: bool = False,
    ) -> User:
        """
        Synchronizes a verified Firebase identity with PostgreSQL using firebase_uid.
        - Finds existing user strictly by firebase_uid.
        - Never auto-merges unlinked accounts solely because email addresses match.
        - Creates new users transactionally with default 'viewer' role and no passwords stored.
        - Updates last_login only when update_last_login=True.
        """
        firebase_uid = str(claims.get("uid") or "").strip()
        email_raw = str(claims.get("email") or "").strip().lower()
        if not firebase_uid:
            raise UnauthorizedException("Firebase token missing user identifier.")
        if not email_raw:
            raise UnauthorizedException("Firebase account does not provide a verified email address.")

        email_verified = bool(claims.get("email_verified", False))
        display_name = str(claims.get("name") or "").strip() or email_raw.split("@")[0]
        picture = claims.get("picture")
        now = datetime.now(timezone.utc)

        # 1. Lookup strictly by Firebase UID
        user = db.query(User).filter(User.firebase_uid == firebase_uid).first()
        if user:
            if not user.is_active:
                raise UnauthorizedException("User account is deactivated.")

            dirty = False
            if user.email_verified != email_verified:
                user.email_verified = email_verified
                dirty = True
            if user.email != email_raw:
                # Ensure email isn't colliding with another account
                email_owner = (
                    db.query(User)
                    .filter(func.lower(User.email) == email_raw, User.id != user.id)
                    .first()
                )
                if not email_owner:
                    user.email = email_raw
                    dirty = True
            if picture and not user.profile_image:
                user.profile_image = picture
                dirty = True
            if not user.full_name and display_name:
                user.full_name = display_name
                dirty = True
            if update_last_login:
                user.last_login = now
                log = ActivityLog(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    user_name=user.full_name,
                    user_role=user.role.capitalize(),
                    action="user_signed_in",
                    action_label="Authenticated via Firebase",
                    entity_type="user",
                    entity_id=user.id,
                    entity_title=user.full_name,
                    details=f"Firebase session synchronized for {user.email}.",
                    created_at=now,
                )
                db.add(log)
                dirty = True

            if dirty:
                try:
                    db.commit()
                    db.refresh(user)
                except Exception:
                    db.rollback()
                    raise
            return user

        # 2. Prevent unsafe silent account merging on matching email (case-insensitive)
        existing_email_user = db.query(User).filter(func.lower(User.email) == email_raw).first()
        if existing_email_user:
            sign_in_provider = (claims.get("firebase") or {}).get("sign_in_provider")

            # Safe auto-synchronization for designated administrator configured in environment
            is_configured_admin = (
                bool(settings.ADMIN_EMAIL)
                and bool(settings.ADMIN_FIREBASE_UID)
                and email_raw == settings.ADMIN_EMAIL.strip().lower()
                and firebase_uid == settings.ADMIN_FIREBASE_UID.strip()
            )
            if is_configured_admin:
                logger.info(
                    "Synchronizing configured administrator %s to UID %s",
                    email_raw,
                    firebase_uid,
                )
                existing_email_user.firebase_uid = firebase_uid
                existing_email_user.role = "admin"
                existing_email_user.email_verified = True
                existing_email_user.is_active = True
                existing_email_user.is_activated = True
                if update_last_login:
                    existing_email_user.last_login = now
                try:
                    db.commit()
                    db.refresh(existing_email_user)
                except Exception:
                    db.rollback()
                    raise
                return existing_email_user

            if existing_email_user.firebase_uid:
                logger.warning(
                    "Firebase sync UID mismatch for user_id=%s (email=%s, provider=%s, incoming_uid=%s)",
                    existing_email_user.id,
                    email_raw,
                    sign_in_provider,
                    firebase_uid,
                )
                raise AccountLinkRequiredException(
                    "This email is already linked to a different Firebase UID in CWS SMART ARCHIVE. "
                    "Sign in with the linked Firebase account or ask an administrator to review your UID link."
                )
            logger.warning(
                "Firebase sync blocked for unlinked user_id=%s (email=%s, provider=%s, incoming_uid=%s)",
                existing_email_user.id,
                email_raw,
                sign_in_provider,
                firebase_uid,
            )
            raise AccountLinkRequiredException(
                "An existing application user with this email is not yet linked to your Firebase UID. "
                "Please ask an administrator to safely link your Firebase UID."
            )

        # 3. Create new PostgreSQL user on first Firebase login/registration with default backend role
        try:
            new_user = User(
                id=f"usr-{uuid.uuid4().hex[:8]}",
                firebase_uid=firebase_uid,
                email=email_raw,
                email_verified=email_verified,
                full_name=display_name,
                role="viewer",  # Authoritative backend default; never trusted from client
                organisation="Centre for Wildlife Studies (CWS)",
                profile_image=picture,
                hashed_password=None,  # Never store passwords in PostgreSQL
                is_active=True,
                is_activated=True,
                last_login=now if update_last_login else None,
            )
            db.add(new_user)
            db.flush()

            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=new_user.id,
                user_name=new_user.full_name,
                user_role=new_user.role.capitalize(),
                action="user_created",
                action_label="Registered Firebase user",
                entity_type="user",
                entity_id=new_user.id,
                entity_title=new_user.full_name,
                details=f"Provisioned PostgreSQL user for Firebase UID {firebase_uid} ({new_user.email}) with role viewer.",
                created_at=now,
            )
            db.add(log)
            db.commit()
            db.refresh(new_user)
            return new_user
        except IntegrityError:
            db.rollback()
            # Handle concurrent first-time sync race safely
            concurrent_user = db.query(User).filter(User.firebase_uid == firebase_uid).first()
            if concurrent_user:
                return concurrent_user
            raise AccountLinkRequiredException()
        except Exception:
            db.rollback()
            raise

    @classmethod
    def validate_firebase_link(
        cls,
        db: Session,
        admin: Optional[User],
        target: Optional[User] = None,
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        firebase_uid: Optional[str] = None,
    ) -> Tuple[User, Dict[str, Any]]:
        """
        Validates administrator authorization, unique case-insensitive user match,
        account eligibility, server-side Firebase identity verification, and UID uniqueness
        without modifying any database records.
        """
        if not admin or admin.role != "admin" or not admin.is_active:
            raise PermissionDeniedException("link Firebase identities (active Admin required)")

        if target is None:
            if user_id:
                target = db.query(User).filter(User.id == user_id.strip()).first()
                if not target:
                    raise NotFoundException(resource="User", identifier=user_id)
            elif email:
                email_lookup = email.strip().lower()
                matches = db.query(User).filter(func.lower(User.email) == email_lookup).all()
                if not matches:
                    raise NotFoundException(resource="User", identifier=email_lookup)
                if len(matches) > 1:
                    raise ValidationErrorException(
                        f"Multiple application users match '{email_lookup}'. Linking aborted."
                    )
                target = matches[0]
            else:
                raise ValidationErrorException("A target user_id or email is required.")

        if not target.is_active or not target.is_activated:
            raise ValidationErrorException("Inactive or unactivated user accounts cannot be linked.")

        email_clean = (target.email or "").strip().lower()
        email_matches = db.query(User).filter(func.lower(User.email) == email_clean).all()
        if len(email_matches) != 1:
            raise ValidationErrorException(
                f"Email '{email_clean}' does not resolve to a single unique workspace user. Linking aborted."
            )

        uid_clean = (firebase_uid or "").strip() or None
        verified_identity = verify_firebase_identity(
            expected_email=email_clean,
            firebase_uid=uid_clean,
        )
        verified_uid = verified_identity["uid"]

        if target.firebase_uid and target.firebase_uid != verified_uid:
            raise DuplicateResourceException("User", "firebase_uid", target.firebase_uid)

        existing_uid_owner = (
            db.query(User)
            .filter(User.firebase_uid == verified_uid, User.id != target.id)
            .first()
        )
        if existing_uid_owner:
            raise DuplicateResourceException("User", "firebase_uid", verified_uid)

        return target, verified_identity

    @classmethod
    def link_firebase_account(
        cls,
        db: Session,
        user_id: Optional[str] = None,
        firebase_uid: Optional[str] = None,
        admin: Optional[User] = None,
        email: Optional[str] = None,
    ) -> User:
        """
        Admin-only safe account linking associating an explicit workspace user record
        with a server-verified Firebase identity while preserving ID, role, profile, and relations.
        """
        target, verified_identity = cls.validate_firebase_link(
            db=db,
            admin=admin,
            user_id=user_id,
            email=email,
            firebase_uid=firebase_uid,
        )
        verified_uid = verified_identity["uid"]

        if target.firebase_uid == verified_uid:
            return target

        try:
            target.firebase_uid = verified_uid
            target.email_verified = bool(verified_identity.get("email_verified", True))
            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=admin.id,  # type: ignore[union-attr]
                user_name=admin.full_name,  # type: ignore[union-attr]
                user_role=admin.role.capitalize(),  # type: ignore[union-attr]
                action="firebase_linked",
                action_label="Linked Firebase identity to user",
                entity_type="user",
                entity_id=target.id,
                entity_title=target.full_name,
                details=(
                    f"Admin {admin.email} linked verified Firebase UID {verified_uid} "  # type: ignore[union-attr]
                    f"to user {target.email} (preserved role={target.role})."
                ),
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(target)
        except IntegrityError:
            db.rollback()
            raise DuplicateResourceException("User", "firebase_uid", verified_uid)
        except Exception:
            db.rollback()
            raise
        return target

    @classmethod
    def register_user(
        cls,
        db: Session,
        data: Dict[str, Any],
        creator: Optional[User] = None,
    ) -> Tuple[User, Optional[str]]:
        """
        Admin-only user pre-provisioning or role update without storing passwords in PostgreSQL.
        """
        email = data["email"].strip().lower()
        full_name = data["full_name"].strip()
        role = data.get("role", "viewer").strip().lower()
        organisation = data.get("organisation") or "Centre for Wildlife Studies (CWS)"
        title = data.get("title")

        if data.get("firebase_uid"):
            raise ValidationErrorException(
                "Manual firebase_uid assignment during user provisioning is disabled. "
                "Use server-verified administrator linking instead."
            )

        if creator and creator.role != "admin" and role == "admin":
            raise PermissionDeniedException("assign administrator privileges")

        email_matches = db.query(User).filter(func.lower(User.email) == email).all()
        if len(email_matches) > 1:
            raise ValidationErrorException(
                f"Multiple user records match '{email}'. Resolve duplicates before updating."
            )
        existing = email_matches[0] if email_matches else None
        if existing:
            if creator and creator.role == "admin":
                try:
                    old_role = existing.role
                    existing.role = role
                    if full_name:
                        existing.full_name = full_name
                    if organisation:
                        existing.organisation = organisation
                    if title is not None:
                        existing.title = title

                    log = ActivityLog(
                        id=str(uuid.uuid4()),
                        user_id=creator.id,
                        user_name=creator.full_name,
                        user_role=creator.role.capitalize(),
                        action="role_assigned",
                        action_label=f"Updated role to {role.upper()}",
                        entity_type="user",
                        entity_id=existing.id,
                        entity_title=existing.full_name,
                        details=f"Admin {creator.email} updated role of {existing.email} from {old_role} to {role}.",
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(log)
                    db.commit()
                    db.refresh(existing)
                    return existing, None
                except Exception:
                    db.rollback()
                    raise
            raise DuplicateResourceException("User", "email", email)

        try:
            user = User(
                id=f"usr-{uuid.uuid4().hex[:8]}",
                firebase_uid=None,
                email=email,
                email_verified=False,
                full_name=full_name,
                role=role,
                organisation=organisation,
                title=title or ("Administrator" if role == "admin" else None),
                profile_image=data.get("profile_image"),
                hashed_password=None,  # Never store passwords in PostgreSQL
                is_activated=True,
                is_active=data.get("is_active", True),
            )
            db.add(user)
            db.flush()

            actor_name = creator.full_name if creator else user.full_name
            actor_role = creator.role.capitalize() if creator else user.role.capitalize()
            actor_id = creator.id if creator else user.id

            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=actor_id,
                user_name=actor_name,
                user_role=actor_role,
                action="user_created",
                action_label=f"Created user account ({user.role.upper()})",
                entity_type="user",
                entity_id=user.id,
                entity_title=user.full_name,
                details=f"Created user {user.email} with role {user.role} in {user.organisation}.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(user)
            return user, None
        except Exception:
            db.rollback()
            raise

    @classmethod
    def update_role(cls, db: Session, user_id: str, new_role: str, admin: User) -> User:
        new_role_clean = new_role.strip().lower()
        if new_role_clean not in ("admin", "reviewer", "editor", "viewer"):
            raise ValidationErrorException(f"Invalid role '{new_role}'. Must be admin, reviewer, editor, or viewer.")

        target = db.query(User).filter(User.id == user_id).first()
        if not target:
            raise NotFoundException(resource="User", identifier=user_id)

        try:
            old_role = target.role
            target.role = new_role_clean
            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=admin.id,
                user_name=admin.full_name,
                user_role=admin.role.capitalize(),
                action="role_assigned",
                action_label=f"Assigned role {new_role_clean.upper()}",
                entity_type="user",
                entity_id=target.id,
                entity_title=target.full_name,
                details=f"Admin {admin.email} changed role of {target.email} from {old_role} to {new_role_clean}.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(target)
        except Exception:
            db.rollback()
            raise
        return target

    @classmethod
    def update_user_status(cls, db: Session, user_id: str, is_active: bool, admin: User) -> User:
        target = db.query(User).filter(User.id == user_id).first()
        if not target:
            raise NotFoundException(resource="User", identifier=user_id)
        if target.id == admin.id and not is_active:
            raise ValidationErrorException("Administrators cannot deactivate their own active account.")

        try:
            target.is_active = is_active
            status_label = "activated" if is_active else "deactivated"
            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=admin.id,
                user_name=admin.full_name,
                user_role=admin.role.capitalize(),
                action="user_status_updated",
                action_label=f"Account {status_label}",
                entity_type="user",
                entity_id=target.id,
                entity_title=target.full_name,
                details=f"Admin {admin.email} {status_label} user account {target.email}.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(target)
        except Exception:
            db.rollback()
            raise
        return target

    @classmethod
    def update_profile(cls, db: Session, user: User, updates: Dict[str, Any]) -> User:
        try:
            changed = []
            if updates.get("full_name"):
                user.full_name = updates["full_name"].strip()
                changed.append("full_name")
            if updates.get("title") is not None:
                user.title = updates["title"].strip()
                changed.append("title")
            if updates.get("organisation"):
                user.organisation = updates["organisation"].strip()
                changed.append("organisation")
            if updates.get("profile_image") is not None:
                user.profile_image = updates["profile_image"]
                changed.append("profile_image")

            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="profile_updated",
                action_label="Updated user profile",
                entity_type="user",
                entity_id=user.id,
                entity_title=user.full_name,
                details=f"Updated profile fields: {', '.join(changed)}." if changed else "Updated profile.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(user)
        except Exception:
            db.rollback()
            raise
        return user

    @classmethod
    def list_users(
        cls,
        db: Session,
        search: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        sort_by: str = "created_at",
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        query = db.query(User)

        if role and role.lower() != "all":
            query = query.filter(User.role == role.strip().lower())

        if is_active is not None:
            query = query.filter(User.is_active == is_active)

        if search and search.strip():
            st = f"%{search.strip().lower()}%"
            query = query.filter(
                or_(
                    User.full_name.ilike(st),
                    User.email.ilike(st),
                    User.title.ilike(st),
                    User.organisation.ilike(st),
                )
            )

        total = query.count()

        if sort_by == "name_asc":
            query = query.order_by(asc(User.full_name))
        elif sort_by == "role_asc":
            query = query.order_by(asc(User.role), asc(User.full_name))
        else:
            query = query.order_by(desc(User.created_at))

        offset = (page - 1) * page_size
        users = query.offset(offset).limit(page_size).all()

        return {
            "success": True,
            "items": [cls.serialize_user(u) for u in users],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @classmethod
    def revoke_user_sessions(cls, db: Session, user: User) -> bool:
        revoked = False
        if user.firebase_uid:
            revoked = revoke_firebase_user_sessions(user.firebase_uid)

        try:
            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="sessions_revoked",
                action_label="Revoked All Sessions",
                entity_type="user",
                entity_id=user.id,
                entity_title=user.full_name,
                details=f"All active device sessions and refresh tokens revoked for {user.email}.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return revoked

