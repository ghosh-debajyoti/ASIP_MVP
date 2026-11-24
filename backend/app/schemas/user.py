from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr


class UserBase(BaseModel):
    email: str
    full_name: str
    role: str = "viewer"
    title: Optional[str] = None
    organisation: Optional[str] = "Centre for Wildlife Studies (CWS)"
    profile_image: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    google_user_id: Optional[str] = None
    password: Optional[str] = None
    auto_activate: bool = False


class UserCreateResponse(BaseModel):
    user: "UserResponse"
    activation_token: Optional[str] = None
    activation_url: Optional[str] = None
    message: str
    success: bool = True


class AccountActivateRequest(BaseModel):
    token: str
    password: str
    confirm_password: Optional[str] = None


class UserLoginRequest(BaseModel):
    email: str
    password: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    title: Optional[str] = None
    organisation: Optional[str] = None
    profile_image: Optional[str] = None


class RoleUpdateRequest(BaseModel):
    role: str


class UserPermissionsSchema(BaseModel):
    canEditMetadata: bool
    canReviewTags: bool
    canAddFacts: bool
    canApproveFacts: bool
    canSyncDrive: bool
    canManageSettings: bool


class UserResponse(BaseModel):
    id: str
    name: str  # alias to full_name for frontend compatibility
    full_name: str
    email: str
    role: str
    title: Optional[str] = None
    organisation: Optional[str] = "Centre for Wildlife Studies (CWS)"
    profile_image: Optional[str] = None
    avatarInitials: str = "CW"
    is_active: bool = True
    is_activated: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CurrentUserResponse(BaseModel):
    user: UserResponse
    permissions: UserPermissionsSchema
    success: bool = True


class RoleSwitchRequest(BaseModel):
    role: str  # admin, reviewer, editor, viewer
