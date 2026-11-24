import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Float, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ImageClassification(Base):
    __tablename__ = "image_classifications"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    media_id = Column(String(64), ForeignKey("media.id", ondelete="CASCADE"), index=True, nullable=False)
    description = Column(Text, nullable=True)
    detected_objects = Column(JSON, default=list, nullable=False)
    keywords = Column(JSON, default=list, nullable=False)
    model_name = Column(String(64), default="gemini-1.5-flash-vision", nullable=False)
    model_version = Column(String(64), default="v1.0", nullable=False)
    confidence_score = Column(Float, nullable=True)
    status = Column(String(32), default="completed", index=True, nullable=False)  # completed, failed, pending
    error_message = Column(Text, nullable=True)
    processed_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    media = relationship("Media", back_populates="classifications")

    __table_args__ = (
        Index("ix_image_classifications_media_status", "media_id", "status"),
    )
