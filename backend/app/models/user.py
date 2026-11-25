import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime
from app.database.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    firebase_uid = Column(String(128), unique=True, index=True, nullable=True)
    google_user_id = Column(String(255), unique=True, index=True, nullable=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    email_verified = Column(Boolean, nullable=False, default=False)
    role = Column(String(32), nullable=False, default="viewer")  # admin, reviewer, editor, viewer
    profile_image = Column(String(512), nullable=True)
    title = Column(String(255), nullable=True)
    organisation = Column(String(255), default="Centre for Wildlife Studies (CWS)", nullable=False)
    hashed_password = Column(String(255), nullable=True)
    activation_token = Column(String(255), nullable=True, index=True)
    activation_token_expires = Column(DateTime(timezone=True), nullable=True)
    is_activated = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
