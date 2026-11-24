import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FactVersion(Base):
    __tablename__ = "fact_versions"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    fact_id = Column(String(64), ForeignKey("facts.id", ondelete="CASCADE"), index=True, nullable=False)
    previous_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    previous_status = Column(String(32), nullable=True)
    new_status = Column(String(32), nullable=True)
    changed_by = Column(String(255), nullable=True)
    change_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    fact = relationship("Fact", back_populates="versions")
