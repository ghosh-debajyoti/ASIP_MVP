from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy import or_, asc, desc
from sqlalchemy.orm import Session
from app.models.activity_log import ActivityLog
from app.models.user import User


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
        user_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 50,
        current_user: Optional[User] = None,
    ) -> Dict[str, Any]:
        query = db.query(ActivityLog)

        # Scope enforcement: non-admins do not see other users' user-management or private drive logs
        if current_user and current_user.role.lower() != "admin":
            query = query.filter(
                or_(
                    ActivityLog.user_id == current_user.id,
                    ActivityLog.entity_type.notin_(["user", "drive"]),
                )
            )

        if entity_type and entity_type.lower() != "all":
            query = query.filter(ActivityLog.entity_type == entity_type.lower())

        if action and action.lower() != "all":
            query = query.filter(ActivityLog.action == action.lower())

        if user_id:
            query = query.filter(ActivityLog.user_id == user_id)

        if date_from:
            try:
                dt_from = datetime.fromisoformat(date_from)
                query = query.filter(ActivityLog.created_at >= dt_from)
            except ValueError:
                pass

        if date_to:
            try:
                dt_to = datetime.fromisoformat(date_to)
                query = query.filter(ActivityLog.created_at <= dt_to)
            except ValueError:
                pass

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
        order_col = asc(ActivityLog.created_at) if sort_order.lower() == "asc" else desc(ActivityLog.created_at)
        items = (
            query.order_by(order_col)
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        serialized = []
        for a in items:
            serialized.append({
                "id": a.id,
                "user_id": a.user_id,
                "user_name": a.user_name,
                "user_role": a.user_role,
                "action": a.action,
                "action_label": a.action_label,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "entity_title": a.entity_title,
                "timestamp": a.created_at.isoformat() if a.created_at else "",
                "details": a.details,
            })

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
