from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from sqlalchemy import or_, desc
from sqlalchemy.orm import Session
from app.models.activity_log import ActivityLog
from app.models.user import User


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ActivityService:
    @classmethod
    def serialize_activity(cls, a: ActivityLog) -> Dict[str, Any]:
        """Serializes ActivityLog matching both existing frontend and Pair 2 spec."""
        ts = a.created_at.isoformat() if a.created_at else ""
        return {
            "id": a.id,
            "activity_id": a.id,
            "user_id": a.user_id,
            "user_name": a.user_name,
            "user_role": a.user_role,
            "action": a.action,
            "event_type": a.action,
            "action_label": a.action_label,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "related_image_id": a.entity_id if a.entity_type in ("media", "ai_review", "tag", "category") else None,
            "entity_title": a.entity_title,
            "details": a.details,
            "description": a.details,
            "timestamp": ts,
            "created_at": ts,
            "metadata": a.metadata_json or {},
        }

    @classmethod
    def get_activity_log(
        cls,
        db: Session,
        search: Optional[str] = None,
        entity_type: Optional[str] = None,
        action: Optional[str] = None,
        event_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Dict[str, Any]:
        query = db.query(ActivityLog)

        filter_action = action or event_type
        if filter_action and filter_action.lower() != "all":
            query = query.filter(ActivityLog.action == filter_action.lower())

        if entity_type and entity_type.lower() != "all":
            query = query.filter(ActivityLog.entity_type == entity_type.lower())

        if search and search.strip():
            st = f"%{search.strip().lower()}%"
            query = query.filter(
                or_(
                    ActivityLog.user_name.ilike(st),
                    ActivityLog.action_label.ilike(st),
                    ActivityLog.entity_title.ilike(st),
                    ActivityLog.details.ilike(st),
                )
            )

        total = query.count()
        items = (
            query.order_by(ActivityLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return {
            "items": [cls.serialize_activity(a) for a in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "success": True,
        }

    @classmethod
    def get_recent_activities(
        cls,
        db: Session,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Returns recent activities sorted chronologically in descending order."""
        items = (
            db.query(ActivityLog)
            .order_by(ActivityLog.created_at.desc())
            .limit(limit)
            .all()
        )
        return [cls.serialize_activity(a) for a in items]

    @classmethod
    def log_event(
        cls,
        db: Session,
        user: Optional[User],
        event_type: str,
        entity_type: str,
        entity_id: str,
        entity_title: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ActivityLog:
        """Utility to create an activity log record."""
        log = ActivityLog(
            user_id=user.id if user else "system",
            user_name=user.full_name if user else "System",
            user_role=user.role.capitalize() if user else "System",
            action=event_type,
            action_label=event_type.replace("_", " ").capitalize(),
            entity_type=entity_type,
            entity_id=entity_id,
            entity_title=entity_title,
            details=description,
            metadata_json=metadata or {},
            created_at=utc_now(),
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log
