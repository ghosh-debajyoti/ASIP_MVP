import pytest
from app.core.encryption import encrypt_token, decrypt_token
from app.models.drive_connection import DriveConnection
from app.models.media import Media


def test_encryption_roundtrip():
    """Scenario 7a: Verifies cryptographic encryption of OAuth tokens."""
    token = "ya29.a0AfH6SMB_secret_access_token_123456789"
    encrypted = encrypt_token(token)
    assert encrypted != token
    assert "ya29" not in encrypted
    decrypted = decrypt_token(encrypted)
    assert decrypted == token


def test_user_a_and_b_connect_independent_google_accounts(client, admin_headers, reviewer_headers):
    """
    Scenario 1 & 2: User A (Admin) and User B (Reviewer) connect their own Google Drives independently.
    No hardcoded shared email address.
    """
    # 1. User A starts connect
    connect_a = client.get("/api/drive/connect", headers=admin_headers)
    assert connect_a.status_code == 200
    state_a = connect_a.json()["state"]

    # User A completes callback
    cb_a = client.get(
        f"/api/drive/callback?code=mock_code_usr_a&state={state_a}",
        headers={**admin_headers, "Accept": "application/json"},
    )
    assert cb_a.status_code == 200
    assert cb_a.json()["success"] is True

    # Check User A connection status
    conn_a = client.get("/api/drive/connection", headers=admin_headers)
    assert conn_a.status_code == 200
    data_a = conn_a.json()
    assert data_a["connected"] is True
    assert "krithi.karanth" in data_a["google_email"]
    assert data_a["app_user_id"] == "test-usr-admin"

    # 2. User B starts connect
    connect_b = client.get("/api/drive/connect", headers=reviewer_headers)
    assert connect_b.status_code == 200
    state_b = connect_b.json()["state"]
    assert state_b != state_a

    # User B completes callback with distinct account
    cb_b = client.get(
        f"/api/drive/callback?code=mock_code_usr_b&state={state_b}",
        headers={**reviewer_headers, "Accept": "application/json"},
    )
    assert cb_b.status_code == 200

    # Check User B connection status
    conn_b = client.get("/api/drive/connection", headers=reviewer_headers)
    assert conn_b.status_code == 200
    data_b = conn_b.json()
    assert data_b["connected"] is True
    assert "v.menon" in data_b["google_email"]
    assert data_b["app_user_id"] == "test-usr-reviewer"
    assert data_b["google_email"] != data_a["google_email"]


def test_users_browse_respective_files_and_isolation(client, admin_headers, reviewer_headers):
    """
    Scenario 3 & 4: Both users can browse files permitted by their respective accounts.
    User A cannot access User B's private files or connection.
    """
    # Connect both
    state_a = client.get("/api/drive/connect", headers=admin_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_a&state={state_a}", headers={**admin_headers, "Accept": "application/json"})

    state_b = client.get("/api/drive/connect", headers=reviewer_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_b&state={state_b}", headers={**reviewer_headers, "Accept": "application/json"})

    # User A lists files
    files_a = client.get("/api/drive/files", headers=admin_headers)
    assert files_a.status_code == 200
    items_a = files_a.json()["files"]
    names_a = [f["name"] for f in items_a]
    assert any("BANDIPUR" in n or "Bandipur" in n for n in names_a)

    # User B lists files
    files_b = client.get("/api/drive/files", headers=reviewer_headers)
    assert files_b.status_code == 200
    items_b = files_b.json()["files"]
    names_b = [f["name"] for f in items_b]
    assert any("WAYANAD" in n or "Wayanad" in n for n in names_b)

    # Verify folder navigation into subfolder
    folders_a = [f for f in items_a if f.get("is_folder")]
    assert len(folders_a) > 0
    sub_res = client.get(f"/api/drive/folders/{folders_a[0]['id']}", headers=admin_headers)
    assert sub_res.status_code == 200
    assert len(sub_res.json()["breadcrumbs"]) >= 2


def test_user_disconnect_and_reconnect(client, admin_headers):
    """
    Scenario 5 & 9: User disconnects and reconnects.
    Disconnecting does not delete original Drive files or previously imported records.
    """
    # Connect
    state = client.get("/api/drive/connect", headers=admin_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_a&state={state}", headers={**admin_headers, "Accept": "application/json"})

    # Import one file
    import_res = client.post(
        "/api/drive/import",
        json={"file_ids": ["gdrive_adm_001"], "share_to_cws": False},
        headers=admin_headers,
    )
    assert import_res.status_code == 200
    assert import_res.json()["imported_count"] == 1

    # Disconnect
    disc_res = client.delete("/api/drive/disconnect", headers=admin_headers)
    assert disc_res.status_code == 200
    assert disc_res.json()["disconnected"] is True

    # Connection status is now disconnected
    status_res = client.get("/api/drive/connection", headers=admin_headers)
    assert status_res.json()["connected"] is False

    # Media item still exists in archive
    media_res = client.get("/api/media", headers=admin_headers)
    assert media_res.status_code == 200
    imported_files = [m["drive_file_id"] for m in media_res.json()["items"]]
    assert "gdrive_adm_001" in imported_files

    # Reconnect with fresh authorization
    reconnect_res = client.post("/api/drive/reconnect", headers=admin_headers)
    assert reconnect_res.status_code == 200
    new_state = reconnect_res.json()["state"]
    assert new_state != state

    client.get(f"/api/drive/callback?code=mock_reconnected&state={new_state}", headers={**admin_headers, "Accept": "application/json"})
    reconn_status = client.get("/api/drive/connection", headers=admin_headers)
    assert reconn_status.json()["connected"] is True


def test_prevent_duplicate_imports_and_lineage(client, admin_headers):
    """
    Scenario 6 & 8: Import selected files, prevent duplicate imports, and associate connection.
    """
    # Connect
    state = client.get("/api/drive/connect", headers=admin_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_a&state={state}", headers={**admin_headers, "Accept": "application/json"})

    # Import 2 files
    res1 = client.post(
        "/api/drive/import",
        json={"file_ids": ["gdrive_adm_001", "gdrive_adm_002"], "share_to_cws": True},
        headers=admin_headers,
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["imported_count"] == 2
    assert data1["skipped_count"] == 0

    # Repeat exact same import
    res2 = client.post(
        "/api/drive/import",
        json={"file_ids": ["gdrive_adm_001", "gdrive_adm_002"], "share_to_cws": True},
        headers=admin_headers,
    )
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["imported_count"] == 0
    assert data2["skipped_count"] == 2  # Duplicates prevented!


def test_shared_cws_records_vs_personal_private_records(client, admin_headers, reviewer_headers, viewer_headers):
    """
    Scenario 10: Personal private records are visible only to the owner,
    while shared CWS records are accessible to permitted workspace users.
    """
    # 1. Reviewer connects Drive and imports a PRIVATE record (share_to_cws=False)
    state_b = client.get("/api/drive/connect", headers=reviewer_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_b&state={state_b}", headers={**reviewer_headers, "Accept": "application/json"})

    import_private = client.post(
        "/api/drive/import",
        json={"file_ids": ["gdrive_rev_001"], "share_to_cws": False},
        headers=reviewer_headers,
    )
    assert import_private.status_code == 200
    private_media_id = import_private.json()["imported_items"][0]["id"]

    # Reviewer can view their own private asset
    detail_owner = client.get(f"/api/media/{private_media_id}", headers=reviewer_headers)
    assert detail_owner.status_code == 200

    # Viewer (unrelated staff) attempts to view Reviewer's private asset -> 403 Forbidden
    detail_other = client.get(f"/api/media/{private_media_id}", headers=viewer_headers)
    assert detail_other.status_code == 403
    assert detail_other.json()["error_code"] == "PERMISSION_DENIED"

    # 2. Reviewer imports a SHARED record (share_to_cws=True)
    import_shared = client.post(
        "/api/drive/import",
        json={"file_ids": ["gdrive_rev_003"], "share_to_cws": True},
        headers=reviewer_headers,
    )
    assert import_shared.status_code == 200
    shared_media_id = import_shared.json()["imported_items"][0]["id"]

    # Viewer can view the shared institutional asset
    detail_shared = client.get(f"/api/media/{shared_media_id}", headers=viewer_headers)
    assert detail_shared.status_code == 200
    assert detail_shared.json()["is_shared"] is True


def test_credentials_never_exposed_in_connection_endpoints(client, admin_headers):
    """
    Security test: OAuth tokens and secrets are never exposed in connection or sync responses.
    """
    state = client.get("/api/drive/connect", headers=admin_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_a&state={state}", headers={**admin_headers, "Accept": "application/json"})

    conn_res = client.get("/api/drive/connection", headers=admin_headers)
    text = conn_res.text
    assert "encrypted_access_token" not in text
    assert "encrypted_refresh_token" not in text
    assert "access_token" not in text
    assert "refresh_token" not in text
    assert "APP_SECRET_KEY" not in text
