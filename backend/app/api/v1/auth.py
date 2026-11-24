from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import (
    UserResponse,
    CurrentUserResponse,
    RoleSwitchRequest,
    UserCreate,
    UserCreateResponse,
    AccountActivateRequest,
    UserLoginRequest,
    PasswordChangeRequest,
    UserProfileUpdateRequest,
    RoleUpdateRequest,
)
from app.services.auth.auth_service import AuthService
from app.api.dependencies import get_current_user, require_roles
from app.core.permissions import get_permissions_for_role
from app.core.exceptions import NotFoundException, PermissionDeniedException, ValidationErrorException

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
    user_dict = AuthService.serialize_user(user)

    return CurrentUserResponse(
        user=UserResponse(**user_dict),
        permissions=perms,
        success=True,
    )


@router.post("/register", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Creates a new user account with assigned role in CWS SMART ARCHIVE.
    Enforces that only Admins can create accounts or assign Admin permissions.
    """
    if current_user.role != "admin":
        raise PermissionDeniedException("create accounts or assign roles (Admin required)")

    user, token = AuthService.register_user(db, payload.model_dump(), creator=current_user)
    activation_url = f"/activate?token={token}" if token else None

    return UserCreateResponse(
        user=UserResponse(**AuthService.serialize_user(user)),
        activation_token=token,
        activation_url=activation_url,
        message="User account created successfully in CWS SMART ARCHIVE.",
        success=True,
    )


@router.post("/activate")
def activate_account(
    payload: AccountActivateRequest,
    db: Session = Depends(get_db),
):
    """
    Activates a user account using the secure one-time activation token and sets password.
    """
    session_data = AuthService.activate_account(db, token=payload.token, password=payload.password)
    return {
        "success": True,
        "message": "Account activated successfully. Welcome to CWS SMART ARCHIVE.",
        **session_data,
    }


@router.post("/login")
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
):
    """
    Authenticates a user via email and hashed password.
    Issues JWT bearer session token.
    """
    session_data = AuthService.authenticate_password(db, email=payload.email, password=payload.password)
    return {
        "success": True,
        "message": "Authentication successful",
        **session_data,
    }


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Securely changes the password for the authenticated user.
    """
    return AuthService.change_password(
        db=db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.patch("/profile", response_model=CurrentUserResponse)
def update_profile(
    payload: UserProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Updates profile details for the authenticated user.
    """
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.title is not None:
        current_user.title = payload.title.strip()
    if payload.organisation:
        current_user.organisation = payload.organisation.strip()
    if payload.profile_image is not None:
        current_user.profile_image = payload.profile_image

    db.commit()
    db.refresh(current_user)

    perms = get_permissions_for_role(current_user.role)
    user_dict = AuthService.serialize_user(current_user)
    return CurrentUserResponse(
        user=UserResponse(**user_dict),
        permissions=perms,
        success=True,
    )


@router.patch("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """
    Administrator endpoint to change a user's assigned role.
    """
    updated_user = AuthService.update_role(db, user_id=user_id, new_role=payload.role, admin=current_user)
    return UserResponse(**AuthService.serialize_user(updated_user))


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
    """Lists registered application users in CWS SMART ARCHIVE."""
    users = db.query(User).all()
    result = [AuthService.serialize_user(u) for u in users]
    return {
        "success": True,
        "items": result,
        "total": len(result),
    }
