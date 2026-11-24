import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index, JSON
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    sync_job_id = Column(String(64), ForeignKey("sync_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    cloud_file_id = Column(String(64), ForeignKey("cloud_files.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_type = Column(String(64), nullable=False, index=True)  # image_metadata_extraction, ai_classification_prep, failed_job_retry
    status = Column(String(32), default="queued", nullable=False, index=True)  # queued, processing, completed, failed, retrying
    progress = Column(Integer, default=0, nullable=False)  # 0 to 100
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    payload = Column(JSON, default=dict, nullable=True)
    result = Column(JSON, default=dict, nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    sync_job = relationship("SyncJob", back_populates="processing_jobs")
    cloud_file = relationship("CloudFile", backref="processing_jobs")
    user = relationship("User", backref="processing_jobs")

    __table_args__ = (
        Index("ix_proc_jobs_user_status", "user_id", "status"),
        Index("ix_proc_jobs_type_status", "job_type", "status"),
    )
