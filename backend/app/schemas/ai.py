from typing import Optional, List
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
