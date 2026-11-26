import os
from typing import Any, Dict, Generator, List, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings

_VALID_CHANNEL_BINDING = {"disable", "prefer", "require"}
_VALID_SSL_MODES = {"disable", "allow", "prefer", "require", "verify-ca", "verify-full"}


def normalize_database_url(url: str) -> str:
    """
    Normalizes database connection URLs across SQLite and PostgreSQL (e.g. Neon, Render).
    - Strips accidental surrounding quotes or 'psql ' copy-paste prefixes.
    - Resolves relative SQLite paths ('sqlite:///./...') to absolute paths relative to backend root.
    - Converts legacy 'postgres://' or generic 'postgresql://' to 'postgresql+psycopg2://'
      for SQLAlchemy 2.0 driver compatibility.
    - Sanitizes PostgreSQL SSL and channel_binding query parameters so malformed/quoted
      values do not trigger psycopg2 OperationalError while preserving valid SSL settings.
    """
    if not url:
        return url

    url = url.strip()
    if url.lower().startswith("psql "):
        url = url[5:].strip()
    url = url.strip("'\"").strip()

    # Resolve relative SQLite paths to absolute backend directory path
    if url.startswith("sqlite:///./"):
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        rel_path = url[len("sqlite:///./"):]
        abs_path = os.path.join(base_dir, rel_path)
        return f"sqlite:///{abs_path}"

    if url.startswith("sqlite"):
        return url

    # Normalise PostgreSQL scheme for psycopg2 driver in SQLAlchemy 2.0
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]

    if url.startswith("postgresql"):
        parts = urlsplit(url)
        if parts.query:
            clean_params: List[Tuple[str, str]] = []
            for raw_k, raw_v in parse_qsl(parts.query, keep_blank_values=True):
                k = raw_k.strip().strip("'\"")
                v = raw_v.strip().strip("'\"")
                if k == "channel_binding":
                    v_lower = v.lower()
                    if v_lower in _VALID_CHANNEL_BINDING:
                        clean_params.append((k, v_lower))
                    # Drop empty or malformed channel_binding values to prevent libpq OperationalError
                    continue
                if k == "sslmode":
                    v_lower = v.lower()
                    if v_lower in _VALID_SSL_MODES:
                        clean_params.append((k, v_lower))
                    continue
                clean_params.append((k, v))
            url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(clean_params), parts.fragment))

    return url


def get_engine_kwargs(db_url: str) -> Dict[str, Any]:
    """Returns dialect-specific engine parameters for connection stability and pooling."""
    kwargs: Dict[str, Any] = {
        "pool_pre_ping": True,
        "echo": False,
    }

    if db_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        # PostgreSQL (Neon serverless / Render PostgreSQL)
        kwargs["pool_recycle"] = 300  # Recycle idle connections before 5m timeouts
        kwargs["pool_size"] = 5       # Conservative pool size for serverless free-tier
        kwargs["max_overflow"] = 10   # Allow burst headroom

    return kwargs


def create_db_engine(db_url: str) -> Engine:
    """Creates a configured SQLAlchemy Engine from a normalized database URL."""
    normalized = normalize_database_url(db_url)
    kwargs = get_engine_kwargs(normalized)
    return create_engine(normalized, **kwargs)


# Application primary engine and sessionmaker
db_url = normalize_database_url(settings.DATABASE_URL)
engine = create_db_engine(db_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency that yields a scoped database session and ensures proper closure."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
