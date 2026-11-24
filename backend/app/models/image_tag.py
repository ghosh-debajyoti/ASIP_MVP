import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ImageTag(Base):
    __tablename__ = "image_tags"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    media_id = Column(String(64), ForeignKey("media.id", ondelete="CASCADE"), index=True, nullable=False)
    tag_name = Column(String(128), index=True, nullable=False)
    tag_source = Column(String(32), default="ai", nullable=False)  # ai, manual, exif
    confidence_score = Column(Float, nullable=True)
    verification_status = Column(String(32), default="pending", index=True, nullable=False)  # pending, verified, rejected
    reviewed_by = Column(String(255), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    media = relationship("Media", back_populates="image_tags")

    __table_args__ = (
        Index("ix_image_tags_media_status", "media_id", "verification_status"),
    )
