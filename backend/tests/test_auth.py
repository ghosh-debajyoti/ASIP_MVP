def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_google_login_url_generation(client):
    response = client.get("/api/auth/google/login")
    assert response.status_code == 200
    assert "auth_url" in response.json()


def test_google_callback(client):
    response = client.get("/api/auth/google/callback?code=mock-code-123")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "access_token" in data
    assert "permissions" in data
    assert data["user"]["role"] in ["admin", "reviewer", "editor", "viewer"]


def test_get_current_user_profile(client, admin_headers):
    response = client.get("/api/auth/me", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["user"]["email"] == "krithi.test@cwsindia.org"
    assert data["permissions"]["canApproveFacts"] is True


def test_switch_role_persona(client):
    response = client.post("/api/auth/switch-role", json={"role": "reviewer"})
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["role"] == "reviewer"
    assert data["permissions"]["canApproveFacts"] is True
    assert data["permissions"]["canManageSettings"] is False


def test_list_users(client, admin_headers):
    response = client.get("/api/auth/users", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["total"] >= 4
