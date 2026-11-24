import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Favourite(Base):
    __tablename__ = "favourites"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    media_id = Column(String(64), ForeignKey("media.id", ondelete="CASCADE"), index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    user = relationship("User")
    media = relationship("Media", back_populates="favourites")

    __table_args__ = (
        UniqueConstraint("user_id", "media_id", name="uq_favourites_user_media"),
        Index("ix_favourites_user_media", "user_id", "media_id"),
    )
