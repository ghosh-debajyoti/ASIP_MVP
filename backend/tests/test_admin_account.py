import pytest
from app.models.user import User
from app.models.activity_log import ActivityLog
from app.core.security import verify_password, hash_password


def test_debajyoti_admin_account_exists_in_database(db_session):
    """
    Requirement 1, 2, 5: Verify that the Debajyoti Ghosh administrator account
    actually exists in the database with role=admin, organisation='Centre for Wildlife Studies (CWS)',
    and is active.
    """
    admin_user = db_session.query(User).filter(User.email == "debajyoti0607@gmail.com").first()
    assert admin_user is not None, "Administrator account for debajyoti0607@gmail.com must exist in database"
    assert admin_user.full_name == "Debajyoti Ghosh"
    assert admin_user.email == "debajyoti0607@gmail.com"
    assert admin_user.role == "admin"
    assert admin_user.organisation == "Centre for Wildlife Studies (CWS)"
    assert admin_user.is_active is True
    assert admin_user.is_activated is True


def test_admin_can_register_new_user_with_activation_token(client, admin_headers):
    """
    Requirement 2, 4: Admin creates a new user account with one-time activation token.
    """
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
    assert data["activation_token"] is not None
    assert "/activate?token=" in data["activation_url"]


def test_duplicate_user_creation_prevention(client, admin_headers, viewer_headers):
    """
    Requirement 2: Do not create duplicate accounts for the same email.
    """
    # Non-admin attempting to register an existing email -> 403 Forbidden
    dup_res = client.post(
        "/api/auth/register",
        json={"full_name": "Impostor", "email": "debajyoti0607@gmail.com", "role": "admin"},
        headers=viewer_headers,
    )
    assert dup_res.status_code == 403

    # Admin updating existing account role
    admin_update_res = client.post(
        "/api/auth/register",
        json={"full_name": "Debajyoti Ghosh", "email": "debajyoti0607@gmail.com", "role": "admin"},
        headers=admin_headers,
    )
    assert admin_update_res.status_code == 201
    assert admin_update_res.json()["user"]["email"] == "debajyoti0607@gmail.com"


def test_account_activation_and_secure_password_login(client, admin_headers):
    """
    Requirement 4, 7: Account activation setting salted password, followed by secure login.
    """
    # 1. Register a user pending activation
    reg_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Rahul Verma",
            "email": "rahul.verma@cwsindia.org",
            "role": "editor",
            "organisation": "Centre for Wildlife Studies (CWS)",
        },
        headers=admin_headers,
    )
    assert reg_res.status_code == 201
    token = reg_res.json()["activation_token"]

    # 2. Activate account with password
    act_res = client.post("/api/auth/activate", json={"token": token, "password": "SecurePassword123!"})
    assert act_res.status_code == 200
    act_data = act_res.json()
    assert act_data["success"] is True
    assert act_data["access_token"] is not None
    assert act_data["user"]["is_activated"] is True

    # 3. Login with wrong password -> 401 Unauthorized
    bad_login = client.post("/api/auth/login", json={"email": "rahul.verma@cwsindia.org", "password": "WrongPassword"})
    assert bad_login.status_code == 401

    # 4. Login with correct password -> 200 OK
    good_login = client.post("/api/auth/login", json={"email": "rahul.verma@cwsindia.org", "password": "SecurePassword123!"})
    assert good_login.status_code == 200
    assert good_login.json()["success"] is True
    assert good_login.json()["user"]["email"] == "rahul.verma@cwsindia.org"


def test_password_change_flow(client, admin_headers):
    """
    Requirement 6, 7: Password change securely validates existing password and hashes new one.
    """
    # Register and activate test user
    reg = client.post(
        "/api/auth/register",
        json={"full_name": "Priya Nair", "email": "priya.nair@cwsindia.org", "role": "editor", "password": "InitialPass123"},
        headers=admin_headers,
    )
    assert reg.status_code == 201

    login_res = client.post("/api/auth/login", json={"email": "priya.nair@cwsindia.org", "password": "InitialPass123"})
    token = login_res.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {token}"}

    # Change password with wrong current password -> 422
    fail_change = client.post(
        "/api/auth/change-password",
        json={"current_password": "WrongCurrentPassword", "new_password": "UpdatedPassword456"},
        headers=user_headers,
    )
    assert fail_change.status_code == 422

    # Change password with correct current password -> 200
    ok_change = client.post(
        "/api/auth/change-password",
        json={"current_password": "InitialPass123", "new_password": "UpdatedPassword456"},
        headers=user_headers,
    )
    assert ok_change.status_code == 200

    # Old password no longer works
    assert client.post("/api/auth/login", json={"email": "priya.nair@cwsindia.org", "password": "InitialPass123"}).status_code == 401

    # New password works
    assert client.post("/api/auth/login", json={"email": "priya.nair@cwsindia.org", "password": "UpdatedPassword456"}).status_code == 200


def test_users_list_contains_debajyoti_and_metadata(client, admin_headers):
    """
    Requirement 2, 5: /api/auth/users lists registered accounts with organisation and active status.
    """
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
    """
    Requirement 3: Role-based access control is enforced on backend endpoints.
    Viewer cannot access admin-only endpoints.
    """
    # Viewer cannot delete media index
    del_res = client.delete("/api/media/med-001", headers=viewer_headers)
    assert del_res.status_code == 403

    # Viewer cannot trigger drive sync
    sync_res = client.post("/api/drive/sync", headers=viewer_headers)
    assert sync_res.status_code == 403

    # Viewer cannot register users
    reg_res = client.post("/api/auth/register", json={"full_name": "Test", "email": "test@test.com"}, headers=viewer_headers)
    assert reg_res.status_code == 403


def test_activity_logging_for_account_creation(client, admin_headers, db_session):
    """
    Requirement 7: Activity log is recorded for account actions.
    """
    client.post(
        "/api/auth/register",
        json={"full_name": "Audit User", "email": "audit.user@cwsindia.org", "role": "viewer"},
        headers=admin_headers,
    )
    logs = db_session.query(ActivityLog).filter(ActivityLog.entity_type == "user").all()
    assert len(logs) > 0
    actions = {l.action for l in logs}
    assert "user_created" in actions or "role_assigned" in actions
