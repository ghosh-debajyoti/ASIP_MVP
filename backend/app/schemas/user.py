from typing import Optional, List, Literal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator


VALID_ROLES = ("admin", "reviewer", "editor", "viewer")


class UserBase(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: str = "viewer"
    title: Optional[str] = Field(None, max_length=255)
    organisation: Optional[str] = Field("Centre for Wildlife Studies (CWS)", max_length=255)
    profile_image: Optional[str] = Field(None, max_length=512)
    is_active: bool = True

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if cleaned not in VALID_ROLES:
            raise ValueError(f"Role must be one of: {', '.join(VALID_ROLES)}")
        return cleaned


class UserCreate(UserBase):
    google_user_id: Optional[str] = None
    firebase_uid: Optional[str] = Field(None, max_length=128)

    @field_validator("firebase_uid")
    @classmethod
    def disallow_manual_firebase_uid(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.strip():
            raise ValueError(
                "Manual firebase_uid assignment during user provisioning is disabled; "
                "use server-verified administrator linking instead."
            )
        return None


class UserCreateResponse(BaseModel):
    user: "UserResponse"
    message: str
    success: bool = True


class FirebaseAccountLinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(..., min_length=1, max_length=64)


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    title: Optional[str] = None
    organisation: Optional[str] = None
    profile_image: Optional[str] = None


class RoleUpdateRequest(BaseModel):
    role: Literal["admin", "reviewer", "editor", "viewer"]


class UserStatusUpdateRequest(BaseModel):
    is_active: bool


class UserPermissionsSchema(BaseModel):
    canEditMetadata: bool
    canReviewTags: bool
    canVerifyRights: bool = False
    canApproveExternalUse: bool = False
    canAddFacts: bool
    canApproveFacts: bool
    canSyncDrive: bool
    canManageSettings: bool
    canManageUsers: bool = False


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    firebase_uid: Optional[str] = None
    name: str  # alias to full_name for frontend compatibility
    full_name: str
    email: str
    email_verified: bool = False
    role: str
    title: Optional[str] = None
    organisation: Optional[str] = "Centre for Wildlife Studies (CWS)"
    profile_image: Optional[str] = None
    avatarInitials: str = "CW"
    is_active: bool = True
    is_activated: bool = True
    last_login: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UserListResponse(BaseModel):
    items: List[UserResponse]
    total: int
    page: int = 1
    page_size: int = 20
    success: bool = True


class CurrentUserResponse(BaseModel):
    user: UserResponse
    permissions: UserPermissionsSchema
    success: bool = True


class RoleSwitchRequest(BaseModel):
    role: str  # admin, reviewer, editor, viewer
