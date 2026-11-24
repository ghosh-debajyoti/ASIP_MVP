import os
import sys
import pytest

# Ensure app is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.user import User
from app.core.security import create_access_token

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    debajyoti = User(
        id="test-usr-debajyoti",
        full_name="Debajyoti Ghosh",
        email="debajyoti0607@gmail.com",
        role="admin",
        title="Administrator & Systems Lead",
        organisation="Centre for Wildlife Studies (CWS)",
        is_active=True,
        is_activated=True,
    )
    admin = User(
        id="test-usr-admin",
        full_name="Dr. Krithi K. Karanth",
        email="krithi.test@cwsindia.org",
        role="admin",
        title="Chief Scientist",
        is_active=True,
    )
    reviewer = User(
        id="test-usr-reviewer",
        full_name="Dr. V. Menon",
        email="v.menon.test@cwsindia.org",
        role="reviewer",
        title="Lead Ecologist",
        is_active=True,
    )
    editor = User(
        id="test-usr-editor",
        full_name="M. Sharma",
        email="m.sharma.test@cwsindia.org",
        role="editor",
        title="Outreach Coordinator",
        is_active=True,
    )
    viewer = User(
        id="test-usr-viewer",
        full_name="Test Staff Viewer",
        email="viewer.test@cwsindia.org",
        role="viewer",
        title="Field Staff",
        is_active=True,
    )
    inactive_user = User(
        id="test-usr-inactive",
        full_name="Inactive Staff",
        email="inactive@cwsindia.org",
        role="viewer",
        title="Former Staff",
        is_active=False,
    )
    session.add_all([debajyoti, admin, reviewer, editor, viewer, inactive_user])
    session.commit()
    session.close()

    yield

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def admin_headers():
    token = create_access_token({"sub": "test-usr-admin", "email": "krithi.test@cwsindia.org", "role": "admin"})
    return {"Authorization": f"Bearer {token}", "X-User-Role": "admin"}


@pytest.fixture
def reviewer_headers():
    token = create_access_token({"sub": "test-usr-reviewer", "email": "v.menon.test@cwsindia.org", "role": "reviewer"})
    return {"Authorization": f"Bearer {token}", "X-User-Role": "reviewer"}


@pytest.fixture
def editor_headers():
    token = create_access_token({"sub": "test-usr-editor", "email": "m.sharma.test@cwsindia.org", "role": "editor"})
    return {"Authorization": f"Bearer {token}", "X-User-Role": "editor"}


@pytest.fixture
def viewer_headers():
    token = create_access_token({"sub": "test-usr-viewer", "email": "viewer.test@cwsindia.org", "role": "viewer"})
    return {"Authorization": f"Bearer {token}", "X-User-Role": "viewer"}
