import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Text, DateTime
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SyncLog(Base):
    __tablename__ = "sync_logs"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    sync_type = Column(String(64), nullable=False, default="manual")  # manual, scheduled
    status = Column(String(32), index=True, nullable=False, default="running")  # idle, syncing, success, error
    files_scanned = Column(Integer, nullable=False, default=0)
    files_added = Column(Integer, nullable=False, default=0)
    files_updated = Column(Integer, nullable=False, default=0)
    files_skipped = Column(Integer, nullable=False, default=0)
    error_count = Column(Integer, nullable=False, default=0)
    error_details = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    triggered_by = Column(String(255), nullable=True)
