import json
from tests.conftest import make_test_firebase_token


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_firebase_session_sync_new_user_gets_viewer_role_and_last_login(client, db_session):
    """First Firebase login provisions PostgreSQL user with default 'viewer' role and last_login."""
    token = make_test_firebase_token(
        uid="fb-new-user-123",
        email="new.researcher@cwsindia.org",
        email_verified=True,
        name="Dr. New Researcher",
        picture="https://example.com/avatar.jpg",
    )
    res = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["user"]["firebase_uid"] == "fb-new-user-123"
    assert data["user"]["email"] == "new.researcher@cwsindia.org"
    assert data["user"]["role"] == "viewer"
    assert data["user"]["email_verified"] is True
    assert data["user"]["last_login"] is not None
    assert data["permissions"]["canManageSettings"] is False


def test_get_current_user_profile(client, admin_headers):
    response = client.get("/api/auth/me", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["user"]["email"] == "krithi.test@cwsindia.org"
    assert data["user"]["firebase_uid"] == "fb-uid-admin"
    assert data["permissions"]["canApproveFacts"] is True


def test_list_users(client, admin_headers):
    response = client.get("/api/auth/users", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["total"] >= 4


def test_firebase_expired_revoked_and_unverified_tokens_rejected(client):
    expired = "test-fb-token::" + json.dumps({"uid": "fb-uid-admin", "email": "krithi.test@cwsindia.org", "expired": True})
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    revoked = "test-fb-token::" + json.dumps({"uid": "fb-uid-admin", "email": "krithi.test@cwsindia.org", "revoked": True})
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {revoked}"}).status_code == 401

    unverified = make_test_firebase_token("fb-unverified-01", "unverified@cwsindia.org", email_verified=False)
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {unverified}"})
    assert res.status_code == 403
    assert res.json()["error_code"] == "EMAIL_NOT_VERIFIED"


def test_revoke_all_sessions(client, admin_headers):
    res = client.post("/api/auth/sessions/revoke-all", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "revoked" in data["message"].lower()

