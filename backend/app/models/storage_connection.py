import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StorageConnection(Base):
    __tablename__ = "storage_connections"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(32), default="google_drive", nullable=False, index=True)  # google_drive, box
    account_email = Column(String(255), nullable=False, index=True)
    account_user_id = Column(String(255), nullable=True, index=True)
    account_name = Column(String(255), nullable=True)
    profile_picture = Column(String(1024), nullable=True)
    encrypted_access_token = Column(Text, nullable=True)
    encrypted_refresh_token = Column(Text, nullable=True)
    token_expiry = Column(DateTime(timezone=True), nullable=True)
    connection_status = Column(String(32), default="active", nullable=False, index=True)  # active, disconnected, expired
    scopes = Column(Text, nullable=True)
    start_page_token = Column(String(255), nullable=True)  # For Google Drive Changes API
    is_cws_shared = Column(Boolean, default=False, nullable=False, index=True)
    connected_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", backref="all_storage_connections")
    cloud_files = relationship("CloudFile", back_populates="storage_connection", cascade="all, delete-orphan")
    sync_jobs = relationship("SyncJob", back_populates="storage_connection", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_storage_conn_user_provider", "user_id", "provider"),
        Index("ix_storage_conn_user_status", "user_id", "connection_status"),
    )
