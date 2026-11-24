from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class UserBase(BaseModel):
    email: str
    full_name: str
    role: str = "viewer"
    title: Optional[str] = None
    profile_image: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    google_user_id: Optional[str] = None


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
    profile_image: Optional[str] = None
    avatarInitials: str = "CW"
    is_active: bool = True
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
