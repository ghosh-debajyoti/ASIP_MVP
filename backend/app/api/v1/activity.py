from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.activity import ActivityListResponse, ActivityLogResponse
from app.services.activity.activity_service import ActivityService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/activity", tags=["Activity Logging"])


@router.get("/recent", response_model=List[ActivityLogResponse])
def get_recent_activities(
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves recent activities sorted chronologically in descending order."""
    return ActivityService.get_recent_activities(db=db, limit=limit)


@router.get("", response_model=ActivityListResponse)
def get_activity_timeline(
    search: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    sort_order: str = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves full audit timeline of application operations and verification events."""
    return ActivityService.get_activity_log(
        db=db,
        search=search,
        entity_type=entity_type,
        action=action,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
        current_user=current_user,
    )
