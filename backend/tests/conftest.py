import json
import os
import sys
from unittest.mock import patch
import pytest

# Ensure app is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from firebase_admin import auth as firebase_auth
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as app_main
from app.core.config import settings
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.user import User

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def make_test_firebase_token(
    uid: str,
    email: str,
    email_verified: bool = True,
    name: str = "Test User",
    picture: str | None = None,
    provider: str = "password",
) -> str:
    payload = {
        "uid": uid,
        "sub": uid,
        "email": email,
        "email_verified": email_verified,
        "name": name,
        "picture": picture,
        "firebase": {"sign_in_provider": provider},
    }
    return "test-fb-token::" + json.dumps(payload)


def _mock_verify_id_token(token: str, app=None, check_revoked: bool = False):
    if token.startswith("test-fb-token::"):
        data = json.loads(token[len("test-fb-token::"):])
        if data.get("expired"):
            raise firebase_auth.ExpiredIdTokenError("Token expired", cause=None)
        if data.get("revoked"):
            raise firebase_auth.RevokedIdTokenError("Token revoked")
        if data.get("disabled"):
            raise firebase_auth.UserDisabledError("User disabled")
        return data
    raise firebase_auth.InvalidIdTokenError("Invalid Firebase token")


@pytest.fixture(autouse=True)
def configure_firebase_test_env(monkeypatch):
    monkeypatch.setattr(settings, "FIREBASE_PROJECT_ID", "cws-smart-archive-67bb9")
    monkeypatch.setattr(settings, "FIREBASE_CHECK_REVOKED", False)
    monkeypatch.setattr(settings, "FIREBASE_REQUIRE_VERIFIED_EMAIL", True)
    monkeypatch.setattr(settings, "SEED_INITIAL_DATA", False)
    monkeypatch.setattr(app_main, "engine", engine)
    with patch("app.core.firebase.firebase_auth.verify_id_token", side_effect=_mock_verify_id_token):
        yield


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    debajyoti = User(
        id="test-usr-debajyoti",
        firebase_uid="fb-uid-debajyoti",
        full_name="Debajyoti Ghosh",
        email="debajyoti0607@gmail.com",
        email_verified=True,
        role="admin",
        title="Administrator & Systems Lead",
        organisation="Centre for Wildlife Studies (CWS)",
        is_active=True,
        is_activated=True,
    )
    admin = User(
        id="test-usr-admin",
        firebase_uid="fb-uid-admin",
        full_name="Dr. Krithi K. Karanth",
        email="krithi.test@cwsindia.org",
        email_verified=True,
        role="admin",
        title="Chief Scientist",
        is_active=True,
        is_activated=True,
    )
    reviewer = User(
        id="test-usr-reviewer",
        firebase_uid="fb-uid-reviewer",
        full_name="Dr. V. Menon",
        email="v.menon.test@cwsindia.org",
        email_verified=True,
        role="reviewer",
        title="Lead Ecologist",
        is_active=True,
        is_activated=True,
    )
    editor = User(
        id="test-usr-editor",
        firebase_uid="fb-uid-editor",
        full_name="M. Sharma",
        email="m.sharma.test@cwsindia.org",
        email_verified=True,
        role="editor",
        title="Outreach Coordinator",
        is_active=True,
        is_activated=True,
    )
    viewer = User(
        id="test-usr-viewer",
        firebase_uid="fb-uid-viewer",
        full_name="Test Staff Viewer",
        email="viewer.test@cwsindia.org",
        email_verified=True,
        role="viewer",
        title="Field Staff",
        is_active=True,
        is_activated=True,
    )
    inactive_user = User(
        id="test-usr-inactive",
        firebase_uid="fb-uid-inactive",
        full_name="Inactive Staff",
        email="inactive@cwsindia.org",
        email_verified=True,
        role="viewer",
        title="Former Staff",
        is_active=False,
        is_activated=True,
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
    token = make_test_firebase_token("fb-uid-admin", "krithi.test@cwsindia.org", name="Dr. Krithi K. Karanth")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def reviewer_headers():
    token = make_test_firebase_token("fb-uid-reviewer", "v.menon.test@cwsindia.org", name="Dr. V. Menon")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def editor_headers():
    token = make_test_firebase_token("fb-uid-editor", "m.sharma.test@cwsindia.org", name="M. Sharma")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def viewer_headers():
    token = make_test_firebase_token("fb-uid-viewer", "viewer.test@cwsindia.org", name="Test Staff Viewer")
    return {"Authorization": f"Bearer {token}"}
