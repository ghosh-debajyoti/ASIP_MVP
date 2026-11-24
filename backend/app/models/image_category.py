import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ImageCategory(Base):
    __tablename__ = "image_categories"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    media_id = Column(String(64), ForeignKey("media.id", ondelete="CASCADE"), index=True, nullable=False)
    category_id = Column(String(64), ForeignKey("categories.id", ondelete="CASCADE"), index=True, nullable=False)
    confidence_score = Column(Float, default=0.90, nullable=False)
    is_manual = Column(Boolean, default=False, nullable=False)  # True = manual user addition/correction; protected from overwrite
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    media = relationship("Media", back_populates="image_categories")
    category = relationship("Category", back_populates="image_categories")

    __table_args__ = (
        UniqueConstraint("media_id", "category_id", name="uq_image_category_media_cat"),
        Index("ix_image_categories_lookup", "media_id", "category_id"),
    )
