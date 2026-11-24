import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ImageEmbedding(Base):
    __tablename__ = "image_embeddings"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    media_id = Column(String(64), ForeignKey("media.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    embedding_vector = Column(JSON, nullable=False)  # Normalized list of floats
    dimension = Column(Integer, default=128, nullable=False)
    model_name = Column(String(64), default="cws-multimodal-embed-v1", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    media = relationship("Media", back_populates="embedding")

    __table_args__ = (
        Index("ix_image_embeddings_media", "media_id"),
    )
