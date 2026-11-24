from typing import Dict, Any, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.activity_log import ActivityLog


class ActivityService:
    @classmethod
    def get_activity_log(
        cls,
        db: Session,
        search: Optional[str] = None,
        entity_type: Optional[str] = None,
        action: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Dict[str, Any]:
        query = db.query(ActivityLog)

        if entity_type and entity_type.lower() != "all":
            query = query.filter(ActivityLog.entity_type == entity_type.lower())

        if action and action.lower() != "all":
            query = query.filter(ActivityLog.action == action.lower())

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

        serialized = []
        for a in items:
            serialized.append({
                "id": a.id,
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
            "items": serialized,
            "total": total,
            "page": page,
            "page_size": page_size,
            "success": True,
        }
