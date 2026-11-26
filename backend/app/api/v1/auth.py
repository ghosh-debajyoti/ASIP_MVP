from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_verified_firebase_claims, require_roles
from app.core.exceptions import PermissionDeniedException
from app.core.permissions import get_permissions_for_role
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import (
    CurrentUserResponse,
    FirebaseAccountLinkRequest,
    RoleUpdateRequest,
    UserCreate,
    UserCreateResponse,
    UserListResponse,
    UserProfileUpdateRequest,
    UserResponse,
    UserStatusUpdateRequest,
)
from app.services.auth.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])


@router.post("/firebase/sync", response_model=CurrentUserResponse)
def sync_firebase_session(
    claims: Dict[str, Any] = Depends(get_verified_firebase_claims),
    db: Session = Depends(get_db),
):
    """
    Explicitly synchronizes a verified Firebase ID token with the PostgreSQL users table
    and updates last_login for the authenticated session.
    """
    user = AuthService.sync_firebase_user(db=db, claims=claims, update_last_login=True)
    perms = get_permissions_for_role(user.role)
    return CurrentUserResponse(
        user=UserResponse(**AuthService.serialize_user(user)),
        permissions=perms,
        success=True,
    )


@router.get("/me", response_model=CurrentUserResponse)
def get_current_user_profile(user: User = Depends(get_current_user)):
    """Retrieves current synchronized user identity, assigned role, and resolved permissions."""
    perms = get_permissions_for_role(user.role)
    user_dict = AuthService.serialize_user(user)
    return CurrentUserResponse(
        user=UserResponse(**user_dict),
        permissions=perms,
        success=True,
    )


@router.post("/firebase/link", response_model=UserResponse)
def link_existing_user_to_firebase(
    payload: FirebaseAccountLinkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """
    Administrator-authorized safe account linking.
    Identifies the Firebase account server-side by the target user's email via Firebase Admin SDK,
    verifies UID, email ownership, and verification status, and fails closed if Admin verification
    credentials are unavailable.
    """
    linked_user = AuthService.link_firebase_account(
        db=db,
        user_id=payload.user_id,
        admin=current_user,
    )
    return UserResponse(**AuthService.serialize_user(linked_user))


@router.post("/register", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Administrator-only user pre-provisioning or role assignment in PostgreSQL.
    Passwords are managed exclusively by Firebase Authentication and never stored here.
    """
    if current_user.role != "admin":
        raise PermissionDeniedException("create accounts or assign roles (Admin required)")

    user, _ = AuthService.register_user(db, payload.model_dump(), creator=current_user)
    return UserCreateResponse(
        user=UserResponse(**AuthService.serialize_user(user)),
        message="User record saved in CWS SMART ARCHIVE.",
        success=True,
    )


@router.patch("/profile", response_model=CurrentUserResponse)
def update_profile(
    payload: UserProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Updates permitted profile fields for the authenticated user."""
    updated_user = AuthService.update_profile(
        db=db,
        user=current_user,
        updates=payload.model_dump(exclude_unset=True),
    )

    perms = get_permissions_for_role(updated_user.role)
    user_dict = AuthService.serialize_user(updated_user)
    return CurrentUserResponse(
        user=UserResponse(**user_dict),
        permissions=perms,
        success=True,
    )


@router.post("/sessions/revoke-all")
def revoke_all_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Revokes all active Firebase sessions and refresh tokens for the current user.
    Enforces that subsequent requests across all devices must reauthenticate.
    """
    revoked = AuthService.revoke_user_sessions(db, current_user)
    return {
        "success": True,
        "revoked_server_side": revoked,
        "message": "All active sessions have been revoked. Please sign in again.",
    }


@router.patch("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """Administrator endpoint to change a user's assigned application role."""
    updated_user = AuthService.update_role(db, user_id=user_id, new_role=payload.role, admin=current_user)
    return UserResponse(**AuthService.serialize_user(updated_user))


@router.patch("/users/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """Administrator endpoint to activate or deactivate a user account."""
    updated_user = AuthService.update_user_status(
        db,
        user_id=user_id,
        is_active=payload.is_active,
        admin=current_user,
    )
    return UserResponse(**AuthService.serialize_user(updated_user))


@router.get("/users", response_model=UserListResponse)
def list_users(
    search: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    sort_by: str = Query("created_at"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """Lists registered application users in CWS SMART ARCHIVE (Admin only)."""
    return AuthService.list_users(
        db=db,
        search=search,
        role=role,
        is_active=is_active,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
