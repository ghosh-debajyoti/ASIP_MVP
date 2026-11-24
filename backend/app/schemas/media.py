from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class TagSuggestion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    source: str = "ai"  # ai, manual, exif, imported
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
    usage_rights_status: str  # known, unknown, restricted
    usage_license: Optional[str] = None
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    owner_user_id: Optional[str] = None
    drive_connection_id: Optional[str] = None
    is_shared: Optional[bool] = True
    created_at: str
    updated_at: str

    # AI Classification, Cloud Storage, and Search Extensions
    categories: List[str] = Field(default_factory=list)
    drive_thumbnail_link: Optional[str] = None
    ai_confidence: Optional[float] = None
    detected_objects: List[str] = Field(default_factory=list)
    visual_elements: List[str] = Field(default_factory=list)
    ai_description: Optional[str] = None
    storage_source: Optional[str] = "google_drive"
    is_favourite: Optional[bool] = False
    relevance_score: Optional[float] = None


class MediaCreate(BaseModel):
    drive_file_id: str
    file_name: str
    mime_type: str
    media_type: str = "image"
    drive_url: str
    thumbnail_url: str
    preview_url: Optional[str] = None
    file_size_bytes: Optional[int] = None
    description: Optional[str] = None
    species_common: Optional[str] = None
    species_scientific: Optional[str] = None
    location: Optional[str] = None
    capture_date: Optional[str] = None
    photographer: Optional[str] = None
    programme: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    usage_rights_status: str = "unknown"
    usage_license: Optional[str] = None
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None


class MediaUpdate(BaseModel):
    file_name: Optional[str] = None
    description: Optional[str] = None
    species_common: Optional[str] = None
    species_scientific: Optional[str] = None
    location: Optional[str] = None
    capture_date: Optional[str] = None
    photographer: Optional[str] = None
    programme: Optional[str] = None
    keywords: Optional[List[str]] = None
    review_status: Optional[str] = None
    usage_rights_status: Optional[str] = None
    usage_license: Optional[str] = None
    credit_requirements: Optional[str] = None
    consent_status: Optional[str] = None
    # AI Classification Updates from Modal
    categories: Optional[List[str]] = None
    ai_description: Optional[str] = None
    detected_objects: Optional[List[str]] = None
    verified_tags: Optional[List[str]] = None


class MediaListResponse(BaseModel):
    items: List[MediaItemResponse]
    total: int
    page: int = 1
    page_size: int = 20
    success: bool = True
