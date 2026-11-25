from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    user_name: str
    user_role: str
    action: str
    action_label: str
    entity_type: str
    entity_id: str
    entity_title: str
    timestamp: str
    details: Optional[str] = None


class ActivityListResponse(BaseModel):
    items: List[ActivityLogResponse]
    total: int
    page: int = 1
    page_size: int = 50
    success: bool = True
