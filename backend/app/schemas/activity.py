from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict


class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_name: str
    user_role: str
    action: str
    action_label: str
    entity_type: str
    entity_id: str
    entity_title: str
    timestamp: str
    details: Optional[str] = None
    # Pair 2 spec fields
    activity_id: Optional[str] = None
    user_id: Optional[str] = None
    event_type: Optional[str] = None
    related_image_id: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ActivityListResponse(BaseModel):
    items: List[ActivityLogResponse]
    total: int
    page: int = 1
    page_size: int = 50
    success: bool = True
