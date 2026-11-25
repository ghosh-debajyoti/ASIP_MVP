import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, JSON, Index
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    user_id = Column(String(64), index=True, nullable=True)
    user_name = Column(String(255), nullable=False)
    user_role = Column(String(64), nullable=False)
    action = Column(String(64), index=True, nullable=False)  # event_type
    action_label = Column(String(255), nullable=False)
    entity_type = Column(String(64), index=True, nullable=False)  # media, fact, ai_review, drive, category, tag
    entity_id = Column(String(64), index=True, nullable=False)  # related_image_id where applicable
    entity_title = Column(String(255), nullable=False)
    details = Column(Text, nullable=True)  # event description
    metadata_json = Column(JSON, default=dict, nullable=True)  # relevant metadata
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)

    __table_args__ = (
        Index("ix_activity_lookup", "entity_type", "created_at"),
        Index("ix_activity_user_created", "user_id", "created_at"),
    )
