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
    file_name: str
    drive_url: str
    thumbnail_url: str
    preview_url: Optional[str] = None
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
    usage_rights_status: str  # known, unknown, restricted
    usage_license: Optional[str] = None
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    owner_user_id: Optional[str] = None
    drive_connection_id: Optional[str] = None
    is_shared: Optional[bool] = True
    created_at: str
    updated_at: str


class MediaCreate(BaseModel):
    drive_file_id: str = Field(..., min_length=1, max_length=255)
    file_name: str = Field(..., min_length=1, max_length=255)
    mime_type: str = Field(..., min_length=1, max_length=128)
    media_type: Literal["image", "video"] = "image"
    drive_url: str = Field(..., min_length=1, max_length=1024)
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
    usage_rights_status: Literal["known", "unknown", "restricted"] = "unknown"
    usage_license: Optional[str] = Field(None, max_length=255)
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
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
    usage_rights_status: Optional[Literal["known", "unknown", "restricted"]] = None
    usage_license: Optional[str] = Field(None, max_length=255)
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    is_shared: Optional[bool] = None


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
