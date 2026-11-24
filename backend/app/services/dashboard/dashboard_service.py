from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.fact import Fact
from app.models.sync_log import SyncLog
from app.services.media.media_service import MediaService
from app.services.facts.facts_service import FactsService


class DashboardService:
    @classmethod
    def get_aggregated_stats(cls, db: Session) -> Dict[str, Any]:
        """Calculates live database-computed operational metrics."""
        total_media = db.query(Media).count()
        photographs = db.query(Media).filter(Media.media_type == "image").count()
        videos = db.query(Media).filter(Media.media_type == "video").count()

        # Count items needing review
        media_with_pending_tags = (
            db.query(MediaTag.media_id)
            .filter(MediaTag.verification_status == "pending")
            .distinct()
            .subquery()
        )
        pending_reviews = (
            db.query(Media)
            .filter((Media.id.in_(media_with_pending_tags.select())) | (Media.review_status == "pending"))
            .count()
        )

        approved_facts = db.query(Fact).filter(Fact.approval_status == "approved").count()
        facts_awaiting_approval = db.query(Fact).filter(Fact.approval_status == "pending").count()
        outdated_facts = db.query(Fact).filter(Fact.approval_status == "outdated").count()

        latest_sync = db.query(SyncLog).order_by(SyncLog.started_at.desc()).first()
        last_sync = None
        if latest_sync:
            last_sync = (
                latest_sync.completed_at.isoformat()
                if latest_sync.completed_at
                else latest_sync.started_at.isoformat()
            )

        return {
            "total_media": total_media,
            "photographs": photographs,
            "videos": videos,
            "pending_reviews": pending_reviews,
            "approved_facts": approved_facts,
            "facts_awaiting_approval": facts_awaiting_approval,
            "outdated_facts": outdated_facts,
            "last_sync_timestamp": last_sync,
            "success": True,
        }

    @classmethod
    def get_recent_media(cls, db: Session, limit: int = 4) -> List[Dict[str, Any]]:
        items = db.query(Media).order_by(Media.created_at.desc()).limit(limit).all()
        return [MediaService.serialize_media_item(m) for m in items]

    @classmethod
    def get_recent_facts(cls, db: Session, limit: int = 3) -> List[Dict[str, Any]]:
        items = db.query(Fact).order_by(Fact.updated_at.desc()).limit(limit).all()
        return [FactsService.serialize_fact(f) for f in items]
