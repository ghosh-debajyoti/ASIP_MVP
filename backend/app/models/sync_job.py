import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SyncJob(Base):
    __tablename__ = "sync_jobs"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    storage_connection_id = Column(String(64), ForeignKey("storage_connections.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_type = Column(String(64), nullable=False, index=True)  # initial_drive_scan, incremental_drive_sync, scheduled_sync
    status = Column(String(32), default="queued", nullable=False, index=True)  # queued, processing, completed, failed, retrying
    progress = Column(Integer, default=0, nullable=False)  # 0 to 100
    total_files = Column(Integer, default=0, nullable=False)
    files_scanned = Column(Integer, default=0, nullable=False)
    files_added = Column(Integer, default=0, nullable=False)
    files_updated = Column(Integer, default=0, nullable=False)
    files_deleted = Column(Integer, default=0, nullable=False)
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    error_message = Column(Text, nullable=True)
    page_token = Column(String(255), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    storage_connection = relationship("StorageConnection", back_populates="sync_jobs")
    user = relationship("User", backref="sync_jobs")
    processing_jobs = relationship("ProcessingJob", back_populates="sync_job", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_sync_jobs_user_status", "user_id", "status"),
        Index("ix_sync_jobs_conn_status", "storage_connection_id", "status"),
    )
