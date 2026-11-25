from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy import or_, asc, desc
from sqlalchemy.orm import Session
from app.models.activity_log import ActivityLog
from app.models.user import User


class ActivityService:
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
            "items": serialized,
            "total": total,
            "page": page,
            "page_size": page_size,
            "success": True,
        }
