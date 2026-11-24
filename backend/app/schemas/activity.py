from typing import Optional, List
from pydantic import BaseModel


class ActivityLogResponse(BaseModel):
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

    class Config:
        from_attributes = True


class ActivityListResponse(BaseModel):
    items: List[ActivityLogResponse]
    total: int
    page: int = 1
    page_size: int = 50
    success: bool = True
