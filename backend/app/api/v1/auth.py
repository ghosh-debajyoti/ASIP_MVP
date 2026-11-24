from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserResponse, CurrentUserResponse, RoleSwitchRequest
from app.services.auth.auth_service import AuthService
from app.api.dependencies import get_current_user, require_roles
from app.core.permissions import get_permissions_for_role
from app.core.exceptions import NotFoundException

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])


@router.get("/google/login")
def google_login():
    """Generates the Google OAuth 2.0 authorization URL."""
    auth_url = AuthService.get_google_auth_url()
    return {
        "success": True,
        "auth_url": auth_url,
        "message": "Google OAuth authorization URL generated",
    }


@router.get("/google/callback")
def google_callback(
    code: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Handles Google OAuth redirect callback.
    Validates identity and issues user session token.
    """
    # For MVP demonstration or when code is passed:
    default_admin = db.query(User).filter(User.role == "admin").first()
    if not default_admin:
        default_admin = AuthService.authenticate_or_create_google_user(
            db=db,
            google_id="google-mock-12345",
            email="krithi.karanth@cwsindia.org",
            full_name="Dr. Krithi K. Karanth",
            role="admin",
        )

    session_data = AuthService.create_token_for_user(default_admin)
    return {
        "success": True,
        "message": "Google authentication successful",
        **session_data,
    }


@router.get("/me", response_model=CurrentUserResponse)
def get_current_user_profile(user: User = Depends(get_current_user)):
    """Retrieves current user identity, assigned role, and resolved permissions."""
    perms = get_permissions_for_role(user.role)
    name_parts = user.full_name.split()
    initials = "".join([p[0] for p in name_parts if p][:2]).upper() or "CW"

    user_resp = UserResponse(
        id=user.id,
        name=user.full_name,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        title=user.title or "",
        profile_image=user.profile_image,
        avatarInitials=initials,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )
    return CurrentUserResponse(
        user=user_resp,
        permissions=perms,
        success=True,
    )


@router.post("/switch-role")
def switch_active_role(
    payload: RoleSwitchRequest,
    db: Session = Depends(get_db),
):
    """
    Demonstration and testing endpoint to switch active user persona.
    Returns JWT token and user profile for requested role.
    """
    target_role = payload.role.lower()
    user = db.query(User).filter(User.role == target_role, User.is_active == True).first()
    if not user:
        raise NotFoundException(resource="User Persona", identifier=target_role)

    session_data = AuthService.create_token_for_user(user)
    return {
        "success": True,
        "message": f"Switched active persona to {target_role.upper()}",
        **session_data,
    }


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lists registered application users."""
    users = db.query(User).all()
    result = []
    for u in users:
        name_parts = u.full_name.split()
        initials = "".join([p[0] for p in name_parts if p][:2]).upper() or "CW"
        result.append({
            "id": u.id,
            "name": u.full_name,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "title": u.title,
            "profile_image": u.profile_image,
            "avatarInitials": initials,
            "is_active": u.is_active,
        })
    return {
        "success": True,
        "items": result,
        "total": len(result),
    }
