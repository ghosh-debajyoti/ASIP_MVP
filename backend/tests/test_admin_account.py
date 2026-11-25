from app.models.user import User
from app.models.activity_log import ActivityLog


def test_debajyoti_admin_account_exists_in_database(db_session):
    admin_user = db_session.query(User).filter(User.email == "debajyoti0607@gmail.com").first()
    assert admin_user is not None
    assert admin_user.full_name == "Debajyoti Ghosh"
    assert admin_user.email == "debajyoti0607@gmail.com"
    assert admin_user.role == "admin"
    assert admin_user.organisation == "Centre for Wildlife Studies (CWS)"
    assert admin_user.is_active is True


def test_admin_can_provision_user_without_storing_password(client, admin_headers, db_session):
    """Admin creates a workspace user record with no password stored in PostgreSQL."""
    payload = {
        "full_name": "Dr. Ananya Rao",
        "email": "ananya.rao@cwsindia.org",
        "role": "reviewer",
        "title": "Field Biologist",
        "organisation": "Centre for Wildlife Studies (CWS)",
    }
    response = client.post("/api/auth/register", json=payload, headers=admin_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["user"]["email"] == "ananya.rao@cwsindia.org"
    assert data["user"]["role"] == "reviewer"

    db_user = db_session.query(User).filter(User.email == "ananya.rao@cwsindia.org").first()
    assert db_user is not None
    assert db_user.hashed_password is None


def test_duplicate_user_creation_prevention(client, admin_headers, viewer_headers):
    dup_res = client.post(
        "/api/auth/register",
        json={"full_name": "Impostor", "email": "debajyoti0607@gmail.com", "role": "admin"},
        headers=viewer_headers,
    )
    assert dup_res.status_code == 403

    admin_update_res = client.post(
        "/api/auth/register",
        json={"full_name": "Debajyoti Ghosh", "email": "debajyoti0607@gmail.com", "role": "admin"},
        headers=admin_headers,
    )
    assert admin_update_res.status_code == 201
    assert admin_update_res.json()["user"]["email"] == "debajyoti0607@gmail.com"


def test_users_list_contains_debajyoti_and_metadata(client, admin_headers):
    res = client.get("/api/auth/users", headers=admin_headers)
    assert res.status_code == 200
    items = res.json()["items"]
    deb = next((u for u in items if u["email"] == "debajyoti0607@gmail.com"), None)
    assert deb is not None
    assert deb["full_name"] == "Debajyoti Ghosh"
    assert deb["role"] == "admin"
    assert deb["organisation"] == "Centre for Wildlife Studies (CWS)"
    assert deb["is_active"] is True


def test_rbac_admin_permissions_enforced(client, admin_headers, viewer_headers):
    assert client.delete("/api/media/med-001", headers=viewer_headers).status_code == 403
    assert client.post("/api/drive/sync", headers=viewer_headers).status_code == 403
    assert (
        client.post(
            "/api/auth/register",
            json={"full_name": "Test", "email": "test@test.com"},
            headers=viewer_headers,
        ).status_code
        == 403
    )


def test_activity_logging_for_account_creation(client, admin_headers, db_session):
    client.post(
        "/api/auth/register",
        json={"full_name": "Audit User", "email": "audit.user@cwsindia.org", "role": "viewer"},
        headers=admin_headers,
    )
    logs = db_session.query(ActivityLog).filter(ActivityLog.entity_type == "user").all()
    assert len(logs) > 0
    actions = {l.action for l in logs}
    assert "user_created" in actions or "role_assigned" in actions
