from typing import Optional, List
from pydantic import BaseModel
from app.schemas.media import TagSuggestion, MediaItemResponse


class TagReviewActionRequest(BaseModel):
    reviewer: Optional[str] = None


class AddManualTagRequest(BaseModel):
    tag_name: str
    reviewer: Optional[str] = None


class AIReviewItemResponse(BaseModel):
    media_id: str
    file_name: str
    thumbnail_url: str
    pending_tags: List[TagSuggestion]
    species_common: Optional[str] = None
    location: Optional[str] = None
