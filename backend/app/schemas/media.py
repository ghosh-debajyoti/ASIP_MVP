from typing import Optional, List, Literal, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class TagSuggestion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    source: str = "ai"  # ai, manual, exif, imported
    category: Optional[str] = None
    confidence: Optional[float] = None
    status: str = "suggested"  # suggested, approved, rejected
    reviewedBy: Optional[str] = None
    reviewedAt: Optional[str] = None


class MediaItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    drive_file_id: str
    source_provider: str = "google_drive"
    parent_folder_id: Optional[str] = None
    file_name: str
    drive_url: str
    original_url: Optional[str] = None
    source_available: bool = True
    thumbnail_url: str
    preview_url: Optional[str] = None
    thumbnail_endpoint: Optional[str] = None
    preview_endpoint: Optional[str] = None
    mime_type: str
    media_type: str  # image, video
    file_size_bytes: Optional[int] = None
    description: Optional[str] = None
    species_common: Optional[str] = None
    species_scientific: Optional[str] = None
    location: Optional[str] = None
    capture_date: Optional[str] = None
    photographer: Optional[str] = None
    programme: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    ai_suggested_tags: List[str] = Field(default_factory=list)
    verified_tags: List[str] = Field(default_factory=list)
    detailed_tags: List[TagSuggestion] = Field(default_factory=list)
    review_status: str  # pending, verified
    ai_analysis_status: str = "not_analyzed"
    ai_model: Optional[str] = None
    ai_processing_ms: Optional[int] = None
    ai_analyzed_at: Optional[str] = None
    ai_error_message: Optional[str] = None
    ai_categories: List[Dict[str, Any]] = Field(default_factory=list)
    ai_wildlife_metadata: Optional[Dict[str, Any]] = None
    usage_rights_status: str  # cleared, restricted, unclear, unknown, pending_verification
    usage_license: Optional[str] = None
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    copyright_holder: Optional[str] = None
    usage_restrictions: Optional[str] = None
    rights_source: Optional[str] = None
    rights_notes: Optional[str] = None
    rights_verified: bool = False
    rights_verified_by: Optional[str] = None
    rights_verified_at: Optional[str] = None
    external_use_eligible: bool = False
    external_use_status: str = "blocked"  # blocked, not_approved, approved
    external_use_block_reason: Optional[str] = None
    external_use_approved_by: Optional[str] = None
    external_use_approved_at: Optional[str] = None
    owner_user_id: Optional[str] = None
    drive_connection_id: Optional[str] = None
    is_shared: Optional[bool] = True
    source_created_at: Optional[str] = None
    source_modified_at: Optional[str] = None
    last_synced_at: Optional[str] = None
    created_at: str
    updated_at: str


class MediaSourceResponse(BaseModel):
    success: bool = True
    media_id: str
    source_provider: Optional[str] = "google_drive"
    drive_file_id: Optional[str] = None
    file_name: str
    mime_type: str
    parent_folder_id: Optional[str] = None
    original_url: Optional[str] = None
    url_source: Literal["webview_link", "drive_file_id", "unavailable"] = "unavailable"
    source_available: bool = False
    accessibility_status: Literal[
        "verified",
        "reference_only",
        "missing_reference",
        "not_found",
        "permission_denied",
        "expired",
        "connection_missing",
        "unavailable",
    ] = "reference_only"
    status_message: str
    auth_mode: Literal["oauth", "api_key", "none"] = "none"
    source_created_at: Optional[str] = None
    source_modified_at: Optional[str] = None
    last_synced_at: Optional[str] = None


class MediaCreate(BaseModel):
    drive_file_id: str = Field(..., min_length=1, max_length=255)
    source_provider: Optional[str] = Field("google_drive", max_length=64)
    parent_folder_id: Optional[str] = Field(None, max_length=255)
    file_name: str = Field(..., min_length=1, max_length=255)
    mime_type: str = Field(..., min_length=1, max_length=128)
    media_type: Literal["image", "video"] = "image"
    drive_url: str = Field("", max_length=1024)
    thumbnail_url: str = Field(..., min_length=1, max_length=1024)
    preview_url: Optional[str] = Field(None, max_length=1024)
    file_size_bytes: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None
    species_common: Optional[str] = Field(None, max_length=255)
    species_scientific: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    capture_date: Optional[str] = Field(None, max_length=32)
    photographer: Optional[str] = Field(None, max_length=255)
    programme: Optional[str] = Field(None, max_length=255)
    keywords: List[str] = Field(default_factory=list)
    usage_rights_status: Literal[
        "cleared",
        "restricted",
        "unclear",
        "unknown",
        "pending_verification",
        "known",
    ] = "unknown"
    usage_license: Optional[str] = Field(None, max_length=255)
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    copyright_holder: Optional[str] = Field(None, max_length=255)
    usage_restrictions: Optional[str] = None
    rights_source: Optional[str] = Field(None, max_length=512)
    rights_notes: Optional[str] = None
    is_shared: bool = True


class MediaUpdate(BaseModel):
    file_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    species_common: Optional[str] = Field(None, max_length=255)
    species_scientific: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    capture_date: Optional[str] = Field(None, max_length=32)
    photographer: Optional[str] = Field(None, max_length=255)
    programme: Optional[str] = Field(None, max_length=255)
    keywords: Optional[List[str]] = None
    review_status: Optional[Literal["pending", "verified"]] = None
    usage_rights_status: Optional[
        Literal["cleared", "restricted", "unclear", "unknown", "pending_verification", "known"]
    ] = None
    usage_license: Optional[str] = Field(None, max_length=255)
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    copyright_holder: Optional[str] = Field(None, max_length=255)
    usage_restrictions: Optional[str] = None
    rights_source: Optional[str] = Field(None, max_length=512)
    rights_notes: Optional[str] = None
    rights_change_reason: Optional[str] = None
    is_shared: Optional[bool] = None


class MediaRightsUpdateRequest(BaseModel):
    usage_rights_status: Literal["cleared", "restricted", "unclear", "unknown", "pending_verification"]
    copyright_holder: Optional[str] = Field(None, max_length=255)
    usage_license: Optional[str] = Field(None, max_length=255)
    usage_restrictions: Optional[str] = None
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    rights_source: Optional[str] = Field(None, max_length=512)
    rights_notes: Optional[str] = None
    reason: Optional[str] = None


class MediaExternalUseDecisionRequest(BaseModel):
    approved: bool
    reason: Optional[str] = None


class RightsAuditEntryResponse(BaseModel):
    id: str
    action: str
    action_label: str
    changed_by: str
    changed_by_role: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    reason: Optional[str] = None
    timestamp: str
    details: Optional[str] = None


class MediaRightsHistoryResponse(BaseModel):
    success: bool = True
    media_id: str
    items: List[RightsAuditEntryResponse]
    total: int


class ExternalMediaExportResponse(BaseModel):
    success: bool = True
    media_id: str
    drive_file_id: str
    file_name: str
    mime_type: str
    original_url: Optional[str] = None
    usage_rights_status: str = "cleared"
    copyright_holder: Optional[str] = None
    usage_license: Optional[str] = None
    credit_requirements: Optional[str] = None
    usage_restrictions: Optional[str] = None
    rights_source: Optional[str] = None
    rights_verified_by: Optional[str] = None
    rights_verified_at: Optional[str] = None
    external_use_approved_by: Optional[str] = None
    external_use_approved_at: Optional[str] = None
    verified_tags: List[str] = Field(default_factory=list)


class MediaTagsBreakdownResponse(BaseModel):
    success: bool = True
    media_id: str
    ai_suggested_tags: List[dict]
    verified_tags: List[dict]
    rejected_tags: List[dict]


class MediaListResponse(BaseModel):
    items: List[MediaItemResponse]
    total: int
    page: int = 1
    page_size: int = 20
    success: bool = True


class MediaFilterOptionsResponse(BaseModel):
    success: bool = True
    species: List[str] = Field(default_factory=list)
    locations: List[str] = Field(default_factory=list)
    photographers: List[str] = Field(default_factory=list)
    programmes: List[str] = Field(default_factory=list)
    categories: List[str] = Field(default_factory=list)
    total_accessible: int = 0
