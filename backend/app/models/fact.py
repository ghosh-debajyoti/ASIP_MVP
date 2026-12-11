import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, Index
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Fact(Base):
    __tablename__ = "facts"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    title = Column(String(255), index=True, nullable=False)
    fact_value = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(64), index=True, nullable=False)  # Programme, Statistics, Conservation, Organisation
    reporting_period = Column(String(128), index=True, nullable=False)
    source_document_name = Column(String(255), nullable=False)
    source_drive_file_id = Column(String(255), index=True, nullable=True)
    source_url = Column(String(1024), nullable=False)
    source_published_at = Column(String(64), nullable=True)
    source_modified_at = Column(DateTime(timezone=True), nullable=True)
    source_indexed_at = Column(DateTime(timezone=True), nullable=True)
    supporting_excerpt = Column(Text, nullable=True)
    approval_status = Column(String(32), index=True, nullable=False, default="pending")  # pending, approved, outdated
    approved_by = Column(String(255), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    last_reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    versions = relationship("FactVersion", back_populates="fact", cascade="all, delete-orphan", order_by="FactVersion.created_at.desc()")

    __table_args__ = (
        Index("ix_facts_category_status", "category", "approval_status"),
        Index("ix_facts_status_updated", "approval_status", "updated_at"),
    )
