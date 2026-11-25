from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardStatsResponse
from app.schemas.media import MediaItemResponse
from app.schemas.fact import FactItemResponse
from app.services.dashboard.dashboard_service import DashboardService
from app.services.ai.tagging_service import TaggingService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard API"])


@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns live database-calculated archive statistics:
    total media, photographs, videos, pending reviews, approved facts,
    and latest synchronisation timestamp.
    """
    return DashboardService.get_aggregated_stats(db, user=current_user)


@router.get("/recent-media", response_model=List[MediaItemResponse])
def get_recent_media_records(
    limit: int = Query(4, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves recently indexed or updated wildlife media records."""
    return DashboardService.get_recent_media(db, limit=limit, user=current_user)


@router.get("/recent-facts", response_model=List[FactItemResponse])
def get_recent_facts_records(
    limit: int = Query(3, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves recently updated institutional facts."""
    return DashboardService.get_recent_facts(db, limit=limit, user=current_user)


@router.get("/pending-reviews", response_model=List[MediaItemResponse])
def get_pending_review_items(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves pending review items for review queue."""
    return TaggingService.get_pending_review_media(db, user=current_user)
