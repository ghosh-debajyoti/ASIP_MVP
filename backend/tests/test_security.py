def test_unauthenticated_request_fails_when_strict(client):
    # Test with invalid bearer token
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    # Handled cleanly with 401
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHORIZED"


def test_viewer_role_restrictions(client, viewer_headers):
    # Viewer attempting to create media -> 403 Forbidden
    media_res = client.post(
        "/api/media",
        json={"drive_file_id": "viewer_illegal", "file_name": "test.jpg", "mime_type": "image/jpeg", "media_type": "image", "drive_url": "x", "thumbnail_url": "y"},
        headers=viewer_headers,
    )
    assert media_res.status_code == 403
    assert media_res.json()["error_code"] == "PERMISSION_DENIED"

    # Viewer attempting to create fact -> 403 Forbidden
    fact_res = client.post(
        "/api/facts",
        json={"title": "Illegal", "fact_value": "x", "category": "Programme", "reporting_period": "y", "source_document_name": "z", "source_url": "w"},
        headers=viewer_headers,
    )
    assert fact_res.status_code == 403

    # Viewer attempting to trigger Drive sync -> 403 Forbidden
    sync_res = client.post("/api/drive/sync", headers=viewer_headers)
    assert sync_res.status_code == 403


def test_editor_cannot_approve_facts(client, editor_headers):
    approve_res = client.post(
        "/api/facts/fact-001/approve",
        json={"reviewer": "M. Sharma"},
        headers=editor_headers,
    )
    assert approve_res.status_code == 403
    assert approve_res.json()["error_code"] == "PERMISSION_DENIED"


def test_credentials_never_exposed_in_api(client, admin_headers):
    # Check that settings/auth endpoints never leak Google Client Secret or APP_SECRET_KEY
    profile_res = client.get("/api/auth/me", headers=admin_headers)
    text_content = profile_res.text
    assert "GOOGLE_CLIENT_SECRET" not in text_content
    assert "APP_SECRET_KEY" not in text_content
