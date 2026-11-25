from typing import List, Callable, Dict, Any, Optional
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import EmailNotVerifiedException, UnauthorizedException
from app.core.firebase import verify_firebase_id_token
from app.core.permissions import check_role_access, check_permission
from app.database.session import get_db
from app.models.user import User
from app.services.auth.auth_service import AuthService


def get_firebase_claims(
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    """
    Extracts and verifies the Firebase Bearer ID token from the Authorization header.
    Strictly enforces token validity, expiration, and revocation.
    """
    if not authorization:
        raise UnauthorizedException("Authentication credentials were not provided.")

    if not authorization.startswith("Bearer "):
        raise UnauthorizedException("Invalid authorization header format. Expected 'Bearer <token>'.")

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise UnauthorizedException("Authentication token is missing.")

    return verify_firebase_id_token(token)


def get_verified_firebase_claims(
    claims: Dict[str, Any] = Depends(get_firebase_claims),
) -> Dict[str, Any]:
    """
    Requires verified email status when email verification enforcement is enabled.
    Rejects unverified accounts before PostgreSQL synchronization.
    """
    email_verified = bool(claims.get("email_verified", False))
    if settings.FIREBASE_REQUIRE_VERIFIED_EMAIL and not email_verified:
        raise EmailNotVerifiedException(
            "Your email address is not verified. Please verify your email in Firebase before continuing."
        )
    return claims


def get_current_user(
    claims: Dict[str, Any] = Depends(get_verified_firebase_claims),
    db: Session = Depends(get_db),
) -> User:
    """
    Resolves and synchronizes the authenticated Firebase user to a PostgreSQL User record.
    Does not mutate last_login on every API request.
    """
    user = AuthService.sync_firebase_user(db=db, claims=claims, update_last_login=False)
    if not user.is_active:
        raise UnauthorizedException("User account is deactivated.")
    return user


def require_roles(allowed_roles: List[str]) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        check_role_access(
            user.role,
            allowed_roles,
            action=f"access this resource (requires: {', '.join(allowed_roles)})",
        )
        return user

    return dependency


def require_permission_dep(permission_key: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        check_permission(
            user.role,
            permission_key,
            action=f"execute this action (requires {permission_key})",
        )
        return user

    return dependency
