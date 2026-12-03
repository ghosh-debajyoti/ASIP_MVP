from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from app.schemas.media import TagSuggestion


class TagReviewActionRequest(BaseModel):
    reviewer: Optional[str] = Field(None, max_length=255)


class AddManualTagRequest(BaseModel):
    tag_name: str = Field(..., min_length=1, max_length=128)
    reviewer: Optional[str] = Field(None, max_length=255)


class AIReviewItemResponse(BaseModel):
    media_id: str
    file_name: str
    thumbnail_url: str
    pending_tags: List[TagSuggestion]
    species_common: Optional[str] = None
    location: Optional[str] = None


class CloudVisionStatusResponse(BaseModel):
    enabled: bool
    api_key_configured: bool
    features: Dict[str, bool]
    monthly_requests_used: int
    monthly_feature_units_used: int
    monthly_request_limit: int
    remaining_budget: int
    month: str
    ai_provider: str = "mock"
    ai_model: Optional[str] = None
    gemini_configured: bool = False
    success: bool = True


class CloudVisionBackgroundQueuedResponse(BaseModel):
    queued: bool = True
    media_id: str
    status: str = "processing"
    message: str
    success: bool = True
