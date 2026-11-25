from typing import Optional
from pydantic import BaseModel, ConfigDict


class DashboardStatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_media: int = 0
    photographs: int = 0
    videos: int = 0
    pending_reviews: int = 0
    approved_facts: int = 0
    facts_awaiting_approval: int = 0
    outdated_facts: int = 0
    last_sync_timestamp: Optional[str] = None
    success: bool = True
