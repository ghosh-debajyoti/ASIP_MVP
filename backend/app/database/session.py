import os
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings

db_url = settings.DATABASE_URL
if db_url.startswith("sqlite:///./"):
    # Resolve relative sqlite path to absolute backend directory path
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    rel_path = db_url[len("sqlite:///./"):]
    abs_path = os.path.join(base_dir, rel_path)
    db_url = f"sqlite:///{abs_path}"

# Engine configuration with dialect-specific arguments
connect_args = {}
if db_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    db_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency that yields a scoped database session and ensures proper closure."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
