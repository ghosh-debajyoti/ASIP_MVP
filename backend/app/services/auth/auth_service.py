import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, Tuple
from urllib.parse import urlencode
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    generate_secure_token,
)
from app.core.permissions import get_permissions_for_role
from app.core.exceptions import (
    NotFoundException,
    UnauthorizedException,
    DuplicateResourceException,
    ValidationErrorException,
    PermissionDeniedException,
)
from app.models.user import User
from app.models.activity_log import ActivityLog


class AuthService:
    @staticmethod
    def get_google_auth_url() -> str:
        if not settings.GOOGLE_CLIENT_ID:
            return f"{settings.FRONTEND_URL}/settings?oauth=mock_ready"

        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": f"openid email profile {settings.GOOGLE_DRIVE_SCOPES}",
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    @staticmethod
    def serialize_user(user: User) -> Dict[str, Any]:
        name_parts = user.full_name.split() if user.full_name else []
        initials = "".join([part[0] for part in name_parts if part][:2]).upper() or "CW"
        return {
            "id": user.id,
            "name": user.full_name,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "title": user.title or ("Administrator" if user.role == "admin" else ""),
            "organisation": user.organisation or "Centre for Wildlife Studies (CWS)",
            "profile_image": user.profile_image,
            "avatarInitials": initials,
            "is_active": user.is_active,
            "is_activated": user.is_activated,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
        }

    @classmethod
    def create_token_for_user(cls, user: User) -> Dict[str, Any]:
        token_payload = {
            "sub": user.id,
            "email": user.email,
            "role": user.role,
            "name": user.full_name,
            "organisation": user.organisation or "Centre for Wildlife Studies (CWS)",
        }
        access_token = create_access_token(token_payload)
        permissions = get_permissions_for_role(user.role)
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": cls.serialize_user(user),
            "permissions": permissions,
        }

    @classmethod
    def authenticate_or_create_google_user(
        cls,
        db: Session,
        google_id: str,
        email: str,
        full_name: str,
        profile_image: Optional[str] = None,
        role: str = "viewer",
    ) -> User:
        user = db.query(User).filter((User.google_user_id == google_id) | (User.email == email)).first()
        if not user:
            user = User(
                id=f"usr-{uuid.uuid4().hex[:8]}",
                google_user_id=google_id,
                email=email,
                full_name=full_name,
                role=role,
                organisation="Centre for Wildlife Studies (CWS)",
                profile_image=profile_image,
                is_active=True,
                is_activated=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            if not user.google_user_id:
                user.google_user_id = google_id
            if profile_image and not user.profile_image:
                user.profile_image = profile_image
            db.commit()
            db.refresh(user)
        return user

    @classmethod
    def register_user(
        cls,
        db: Session,
        data: Dict[str, Any],
        creator: Optional[User] = None,
    ) -> Tuple[User, Optional[str]]:
        """
        Creates or updates a user account in the system database.
        Enforces unique email, role restrictions, and audit logging.
        """
        email = data["email"].strip().lower()
        full_name = data["full_name"].strip()
        role = data.get("role", "viewer").strip().lower()
        organisation = data.get("organisation") or "Centre for Wildlife Studies (CWS)"
        title = data.get("title")

        # Check existing user with this email
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            # If an account already exists, only an authorized admin can update it
            if creator and creator.role == "admin":
                old_role = existing.role
                existing.role = role
                if full_name:
                    existing.full_name = full_name
                if organisation:
                    existing.organisation = organisation
                if title:
                    existing.title = title
                if data.get("password"):
                    existing.hashed_password = hash_password(data["password"])
                    existing.is_activated = True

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
            else:
                raise DuplicateResourceException("User", "email", email)

        # Privilege escalation prevention:
        # If creator exists and is not admin, cannot assign admin role
        if creator and creator.role != "admin" and role == "admin":
            raise PermissionDeniedException("assign administrator privileges")

        user_id = f"usr-{uuid.uuid4().hex[:8]}"
        activation_token = None
        hashed_pw = None
        is_activated = False

        if data.get("password"):
            if len(data["password"]) < 6:
                raise ValidationErrorException("Password must be at least 6 characters.")
            hashed_pw = hash_password(data["password"])
            is_activated = True
        elif data.get("auto_activate"):
            is_activated = True
        else:
            activation_token = generate_secure_token()
            is_activated = False

        user = User(
            id=user_id,
            email=email,
            full_name=full_name,
            role=role,
            organisation=organisation,
            title=title or ("Administrator" if role == "admin" else None),
            profile_image=data.get("profile_image"),
            hashed_password=hashed_pw,
            activation_token=activation_token,
            activation_token_expires=datetime.now(timezone.utc) + timedelta(hours=48) if activation_token else None,
            is_activated=is_activated,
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
        return user, activation_token

    @classmethod
    def activate_account(cls, db: Session, token: str, password: str) -> Dict[str, Any]:
        """
        Activates user account using secure token and sets initial password.
        """
        if not password or len(password) < 6:
            raise ValidationErrorException("Password must be at least 6 characters.")

        user = db.query(User).filter(User.activation_token == token).first()
        if not user:
            raise ValidationErrorException("Invalid or unrecognized account activation token.")

        if user.activation_token_expires:
            # Handle naive or aware datetime comparison safely
            expires = user.activation_token_expires
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
            if expires < datetime.now(timezone.utc):
                raise ValidationErrorException("Activation token has expired. Please request a new invitation.")

        user.hashed_password = hash_password(password)
        user.is_activated = True
        user.is_active = True
        user.activation_token = None
        user.activation_token_expires = None

        log = ActivityLog(
            id=str(uuid.uuid4()),
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="account_activated",
            action_label="Activated user account and configured password",
            entity_type="user",
            entity_id=user.id,
            entity_title=user.full_name,
            details=f"User {user.email} activated account and set credentials.",
            created_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.commit()
        db.refresh(user)

        return cls.create_token_for_user(user)

    @classmethod
    def authenticate_password(cls, db: Session, email: str, password: str) -> Dict[str, Any]:
        """
        Authenticates user via email and hashed password.
        """
        email_clean = email.strip().lower()
        user = db.query(User).filter(User.email == email_clean).first()
        if not user or not user.is_active:
            raise UnauthorizedException("Invalid email or password.")

        if not user.hashed_password:
            raise UnauthorizedException("Account has no password configured. Please activate your account or sign in with Google.")

        if not verify_password(password, user.hashed_password):
            raise UnauthorizedException("Invalid email or password.")

        if not user.is_activated:
            raise UnauthorizedException("Account is pending activation. Please use your activation link.")

        return cls.create_token_for_user(user)

    @classmethod
    def change_password(cls, db: Session, user: User, current_password: str, new_password: str) -> Dict[str, Any]:
        """
        Changes user password after verifying current password.
        """
        if user.hashed_password:
            if not verify_password(current_password, user.hashed_password):
                raise ValidationErrorException("Current password is incorrect.")

        if not new_password or len(new_password) < 6:
            raise ValidationErrorException("New password must be at least 6 characters.")

        user.hashed_password = hash_password(new_password)
        log = ActivityLog(
            id=str(uuid.uuid4()),
            user_id=user.id,
            user_name=user.full_name,
            user_role=user.role.capitalize(),
            action="password_changed",
            action_label="Updated account password",
            entity_type="user",
            entity_id=user.id,
            entity_title=user.full_name,
            details=f"User {user.email} updated their account password.",
            created_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.commit()
        db.refresh(user)
        return {"success": True, "message": "Password changed successfully."}

    @classmethod
    def update_role(cls, db: Session, user_id: str, new_role: str, admin: User) -> User:
        """
        Admin-only operation to change a user's assigned role.
        """
        new_role_clean = new_role.strip().lower()
        if new_role_clean not in ("admin", "reviewer", "editor", "viewer"):
            raise ValidationErrorException(f"Invalid role '{new_role}'. Must be admin, reviewer, editor, or viewer.")

        target = db.query(User).filter(User.id == user_id).first()
        if not target:
            raise NotFoundException(resource="User", identifier=user_id)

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
        return target
