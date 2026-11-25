import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, BigInteger, Integer, Text, DateTime, JSON, Index, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Media(Base):
    __tablename__ = "media"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    drive_file_id = Column(String(255), unique=True, index=True, nullable=False)
    file_name = Column(String(255), index=True, nullable=False)
    mime_type = Column(String(128), nullable=False)
    media_type = Column(String(32), index=True, nullable=False)  # image, video
    drive_url = Column(String(1024), nullable=False)
    thumbnail_url = Column(String(1024), nullable=False)
    preview_url = Column(String(1024), nullable=True)
    file_size_bytes = Column(BigInteger, nullable=True)
    description = Column(Text, nullable=True)
    species_common = Column(String(255), index=True, nullable=True)
    species_scientific = Column(String(255), index=True, nullable=True)
    location = Column(String(255), index=True, nullable=True)
    capture_date = Column(String(32), nullable=True)
    photographer = Column(String(255), index=True, nullable=True)
    programme = Column(String(255), index=True, nullable=True)
    keywords = Column(JSON, default=list, nullable=False)
    usage_rights_status = Column(String(32), index=True, nullable=False, default="unknown")  # known, unknown, restricted
    usage_license = Column(String(255), nullable=True)
    credit_requirements = Column(Text, nullable=True)
    consent_status = Column(Text, nullable=True)
    review_status = Column(String(32), index=True, nullable=False, default="pending")  # pending, verified
    ai_analysis_status = Column(String(32), index=True, nullable=False, default="not_analyzed")  # not_analyzed, completed, uncertain, failed
    ai_model = Column(String(128), nullable=True)
    ai_processing_ms = Column(Integer, nullable=True)
    ai_image_hash = Column(String(64), index=True, nullable=True)
    ai_analyzed_at = Column(DateTime(timezone=True), nullable=True)
    ai_error_message = Column(Text, nullable=True)
    ai_categories = Column(JSON, default=list, nullable=False)
    ai_wildlife_metadata = Column(JSON, nullable=True)
    source_created_at = Column(DateTime(timezone=True), nullable=True)
    source_modified_at = Column(DateTime(timezone=True), nullable=True)
    last_synced_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    owner_user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    drive_connection_id = Column(String(64), ForeignKey("drive_connections.id", ondelete="SET NULL"), nullable=True, index=True)
    is_shared = Column(Boolean, default=False, nullable=False, index=True)

    # Cloud storage & AI classification fields
    storage_source = Column(String(32), default="google_drive", nullable=False, index=True)  # google_drive, box
    ai_description = Column(Text, nullable=True)
    ai_confidence = Column(Float, nullable=True)
    detected_objects = Column(JSON, default=list, nullable=False)

    tags = relationship("MediaTag", back_populates="media", cascade="all, delete-orphan", order_by="MediaTag.created_at")
    drive_connection = relationship("DriveConnection", back_populates="media_items")
    owner = relationship("User", foreign_keys=[owner_user_id])

    # AI Classification and Search Relationships
    classifications = relationship("ImageClassification", back_populates="media", cascade="all, delete-orphan", order_by="desc(ImageClassification.created_at)")
    image_categories = relationship("ImageCategory", back_populates="media", cascade="all, delete-orphan")
    image_tags = relationship("ImageTag", back_populates="media", cascade="all, delete-orphan", order_by="ImageTag.created_at")
    embedding = relationship("ImageEmbedding", back_populates="media", uselist=False, cascade="all, delete-orphan")
    favourites = relationship("Favourite", back_populates="media", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_media_search_composite", "species_common", "location", "photographer"),
        Index("ix_media_scope_status", "owner_user_id", "is_shared", "review_status"),
        Index("ix_media_type_status", "media_type", "review_status"),
        Index("ix_media_created_at", "created_at"),
    )
