import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DriveConnection(Base):
    __tablename__ = "drive_connections"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    app_user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    google_user_id = Column(String(255), nullable=True, index=True)
    google_email = Column(String(255), nullable=False, index=True)
    profile_picture = Column(String(1024), nullable=True)
    encrypted_access_token = Column(Text, nullable=True)
    encrypted_refresh_token = Column(Text, nullable=True)
    token_expiry = Column(DateTime(timezone=True), nullable=True)
    connection_status = Column(String(32), default="active", nullable=False, index=True)  # active, disconnected, expired
    is_cws_shared = Column(Boolean, default=False, nullable=False, index=True)  # CWS organizational archive flag
    scope = Column(Text, nullable=True)
    connected_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", backref="drive_connections")
    media_items = relationship("Media", back_populates="drive_connection")

    __table_args__ = (
        Index("ix_drive_conn_user_status", "app_user_id", "connection_status"),
    )
