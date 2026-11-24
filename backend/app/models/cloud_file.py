import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, BigInteger, Boolean, DateTime, Text, ForeignKey, Index, JSON
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CloudFile(Base):
    __tablename__ = "cloud_files"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    storage_connection_id = Column(String(64), ForeignKey("storage_connections.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    drive_file_id = Column(String(255), nullable=False, index=True)
    file_name = Column(String(255), nullable=False, index=True)
    mime_type = Column(String(128), nullable=False, index=True)
    file_extension = Column(String(32), nullable=True, index=True)
    file_size_bytes = Column(BigInteger, nullable=True)
    web_view_link = Column(String(1024), nullable=True)
    thumbnail_link = Column(String(1024), nullable=True)
    icon_link = Column(String(1024), nullable=True)
    md5_checksum = Column(String(64), nullable=True, index=True)
    parent_folder_id = Column(String(255), nullable=True, index=True)
    drive_created_at = Column(DateTime(timezone=True), nullable=True)
    drive_modified_at = Column(DateTime(timezone=True), nullable=True)
    is_trashed = Column(Boolean, default=False, nullable=False, index=True)
    sync_status = Column(String(32), default="synced", nullable=False, index=True)  # synced, pending_classification, classified, deleted, error
    metadata_json = Column(JSON, default=dict, nullable=False)
    media_id = Column(String(64), ForeignKey("media.id", ondelete="SET NULL"), nullable=True, index=True)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    storage_connection = relationship("StorageConnection", back_populates="cloud_files")
    user = relationship("User", backref="cloud_files")
    media = relationship("Media", backref="cloud_file_records")

    __table_args__ = (
        Index("ix_cloud_files_conn_drive_id", "storage_connection_id", "drive_file_id", unique=True),
        Index("ix_cloud_files_user_status", "user_id", "is_trashed", "sync_status"),
        Index("ix_cloud_files_mime", "mime_type"),
    )
