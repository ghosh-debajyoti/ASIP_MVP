from typing import Optional, List, Callable
from fastapi import Depends, Header
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.core.security import decode_access_token
from app.core.permissions import check_role_access, check_permission
from app.core.exceptions import UnauthorizedException, PermissionDeniedException


def get_current_user(
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None),
    x_user_role: Optional[str] = Header(None, alias="X-User-Role"),
    x_user_id: Optional[str] = Header(None, alias="X-User-Id"),
    x_user_email: Optional[str] = Header(None, alias="X-User-Email"),
) -> User:
    """
    Extracts the authenticated user.
    Supports JWT Bearer token authentication, as well as development/persona header override
    (X-User-Role / X-User-Id) to seamlessly support frontend live persona switching.
    """
    user: Optional[User] = None

    # 1. Bearer Token
    if authorization:
        if not authorization.startswith("Bearer "):
            raise UnauthorizedException("Invalid authorization header format. Expected 'Bearer <token>'.")
        token = authorization.split(" ", 1)[1].strip()
        try:
            payload = decode_access_token(token)
            user_id = payload.get("sub")
            if not user_id:
                raise UnauthorizedException("Token missing subject identifier.")
            user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
            if not user:
                raise UnauthorizedException("User account not found or deactivated.")
            return user
        except UnauthorizedException:
            raise
        except Exception:
            raise UnauthorizedException("Invalid or expired session token.")

    # 2. X-User-Id or X-User-Email
    if not user and x_user_id:
        user = db.query(User).filter(User.id == x_user_id, User.is_active == True).first()

    if not user and x_user_email:
        user = db.query(User).filter(User.email == x_user_email, User.is_active == True).first()

    # 3. X-User-Role (matches the frontend Persona switcher)
    if not user and x_user_role:
        user = db.query(User).filter(User.role == x_user_role.lower(), User.is_active == True).first()

    # 4. Default fallback for development/MVP demonstration
    if not user:
        user = db.query(User).filter(User.role == "admin", User.is_active == True).first()
        if not user:
            user = db.query(User).first()

    if not user:
        raise UnauthorizedException("No active user account found.")

    return user


def require_roles(allowed_roles: List[str]) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        check_role_access(user.role, allowed_roles, action=f"access this resource (requires: {', '.join(allowed_roles)})")
        return user
    return dependency


def require_permission_dep(permission_key: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        check_permission(user.role, permission_key, action=f"execute this action (requires {permission_key})")
        return user
    return dependency
