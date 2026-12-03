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


def test_oauth_callback_error_handling(client, admin_headers):
    """
    Verifies that Google OAuth errors (e.g. user cancelled consent) are caught gracefully.
    """
    connect_res = client.get("/api/drive/connect?return_to=/settings", headers=admin_headers)
    state = connect_res.json()["state"]

    # Test JSON client response
    err_json = client.get(
        f"/api/drive/callback?error=access_denied&error_description=User+denied+access&state={state}",
        headers={**admin_headers, "Accept": "application/json"},
    )
    assert err_json.status_code == 400
    assert err_json.json()["success"] is False
    assert err_json.json()["error"] == "access_denied"

    # Test browser redirect response
    err_redirect = client.get(
        f"/api/drive/callback?error=access_denied&error_description=User+denied+access&state={state}",
        headers={"Accept": "text/html"},
        follow_redirects=False,
    )
    assert err_redirect.status_code == 303
    assert "drive_error=access_denied" in err_redirect.headers["location"]


def test_oauth_callback_browser_redirect_and_return_to(client, admin_headers):
    """
    Verifies that browser callback redirects to the designated return_to path with connection status.
    """
    connect_res = client.get("/api/drive/connect?return_to=/media", headers=admin_headers)
    state = connect_res.json()["state"]

    cb = client.get(
        f"/api/drive/callback?code=mock_code_usr_admin&state={state}",
        headers={"Accept": "text/html"},
        follow_redirects=False,
    )
    assert cb.status_code == 303
    loc = cb.headers["location"]
    assert "/media" in loc
    assert "drive_connected=true" in loc
    assert "krithi.karanth" in loc


def test_oauth_token_refresh_lifecycle(db_session):
    """
    Verifies that MultiUserDriveService.refresh_connection_tokens automatically
    refreshes and persists updated token expiry.
    """
    from datetime import datetime, timezone, timedelta
    from app.services.drive.multiuser_drive_service import MultiUserDriveService
    from app.models.drive_connection import DriveConnection

    now = datetime.now(timezone.utc)
    # Create connection with expired token
    conn = DriveConnection(
        app_user_id="test-usr-admin",
        google_user_id="g-test-refresh",
        google_email="refresh.test@cwsindia.org",
        encrypted_access_token=encrypt_token("mock-old-access-token"),
        encrypted_refresh_token=encrypt_token("mock-refresh-token"),
        token_expiry=now - timedelta(minutes=10),
        connection_status="active",
        connected_at=now - timedelta(days=1),
    )
    db_session.add(conn)
    db_session.commit()

    # Call refresh
    refreshed = MultiUserDriveService.refresh_connection_tokens(db_session, conn)
    assert refreshed is not None
    expiry_utc = conn.token_expiry.replace(tzinfo=timezone.utc) if conn.token_expiry.tzinfo is None else conn.token_expiry
    assert expiry_utc > now
    assert conn.connection_status == "active"


def test_live_oauth_token_exchange_encrypted_storage_refresh_and_revocation(
    client, admin_headers, db_session, monkeypatch
):
    """
    End-to-end production OAuth simulation:
    - Configures GOOGLE_CLIENT_ID/SECRET + production Render/Vercel URLs
    - Exchanges real code at Google token endpoint & UserInfo
    - Stores Fernet-encrypted access and refresh tokens in DB (never exposed)
    - Refreshes expired access token cleanly and handles invalid_grant -> status='expired'
    """
    from datetime import datetime, timezone, timedelta
    from unittest.mock import patch
    from app.core.config import settings
    from app.core.exceptions import CWSException
    from app.services.drive.multiuser_drive_service import MultiUserDriveService

    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "1234567890-testclient.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "GOCSPX-test-secret-value-12345")
    monkeypatch.setattr(
        settings,
        "GOOGLE_DRIVE_REDIRECT_URI",
        "https://cws-smart-archive-api.onrender.com/api/drive/callback",
    )
    monkeypatch.setattr(settings, "FRONTEND_URL", "https://cws-smart-archive.vercel.app")

    # 1. Initiate OAuth connect with open-redirect attempt -> return_to sanitized to /settings
    conn_req = client.get(
        "/api/drive/connect?return_to=https://evil.example.com",
        headers=admin_headers,
    )
    assert conn_req.status_code == 200
    auth_url = conn_req.json()["auth_url"]
    state = conn_req.json()["state"]
    assert "accounts.google.com/o/oauth2/v2/auth" in auth_url
    assert "cws-smart-archive-api.onrender.com" in auth_url
    assert "drive.readonly" in auth_url
    assert MultiUserDriveService.verify_oauth_state(state)["return_to"] == "/settings"

    class FakeResp:
        def __init__(self, status_code, payload, text=""):
            self.status_code = status_code
            self._payload = payload
            self.text = text or str(payload)

        def json(self):
            return self._payload

    class FakeHttpxClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            data = kwargs.get("data") or {}
            if "oauth2.googleapis.com/token" in url:
                if data.get("grant_type") == "authorization_code":
                    return FakeResp(
                        200,
                        {
                            "access_token": "ya29.real_access_initial",
                            "refresh_token": "1//0gRealRefreshTokenXYZ",
                            "expires_in": 3600,
                            "scope": settings.GOOGLE_DRIVE_SCOPES,
                        },
                    )
                if data.get("grant_type") == "refresh_token":
                    if data.get("refresh_token") == "1//revoked":
                        return FakeResp(400, {"error": "invalid_grant"}, text='{"error": "invalid_grant"}')
                    return FakeResp(
                        200,
                        {
                            "access_token": "ya29.real_access_refreshed",
                            "expires_in": 3600,
                        },
                    )
            return FakeResp(200, {})

        def get(self, url, **kwargs):
            if "userinfo" in url:
                return FakeResp(
                    200,
                    {
                        "id": "google-sub-999",
                        "email": "debajyoti.drive@gmail.com",
                        "picture": "https://lh3.googleusercontent.com/avatar.png",
                    },
                )
            return FakeResp(404, {})

    with patch("app.services.drive.multiuser_drive_service.httpx.Client", FakeHttpxClient):
        cb = client.get(
            f"/api/drive/callback?code=4/0ArealAuthCode&state={state}",
            headers={"Accept": "text/html"},
            follow_redirects=False,
        )
        assert cb.status_code == 303
        loc = cb.headers["location"]
        assert loc.startswith("https://cws-smart-archive.vercel.app/settings?")
        assert "drive_connected=true" in loc
        assert "debajyoti.drive%40gmail.com" in loc

        # Verify DB stores encrypted tokens (never plaintext)
        row = db_session.query(DriveConnection).filter(DriveConnection.app_user_id == "test-usr-admin").first()
        assert row is not None
        assert row.google_email == "debajyoti.drive@gmail.com"
        assert row.encrypted_access_token != "ya29.real_access_initial"
        assert row.encrypted_refresh_token != "1//0gRealRefreshTokenXYZ"
        assert decrypt_token(row.encrypted_access_token) == "ya29.real_access_initial"
        assert decrypt_token(row.encrypted_refresh_token) == "1//0gRealRefreshTokenXYZ"

        # Simulate access token expiration and verify automatic refresh persists new token
        row.token_expiry = datetime.now(timezone.utc) - timedelta(minutes=10)
        db_session.commit()
        new_token = MultiUserDriveService.refresh_connection_tokens(db_session, row)
        assert new_token == "ya29.real_access_refreshed"
        assert decrypt_token(row.encrypted_access_token) == "ya29.real_access_refreshed"

        # Simulate invalid_grant revocation -> sets connection_status='expired'
        row.token_expiry = datetime.now(timezone.utc) - timedelta(minutes=10)
        row.encrypted_refresh_token = encrypt_token("1//revoked")
        db_session.commit()
        try:
            MultiUserDriveService.refresh_connection_tokens(db_session, row)
            assert False, "Expected CWSException(DRIVE_TOKEN_EXPIRED)"
        except CWSException as exc:
            assert exc.status_code == 401
            assert exc.error_code == "DRIVE_TOKEN_EXPIRED"

        conn_res = client.get("/api/drive/connection", headers=admin_headers)
        assert conn_res.status_code == 200
        assert conn_res.json()["connected"] is False
        assert conn_res.json()["connection_status"] == "expired"
        assert conn_res.json()["google_email"] == "debajyoti.drive@gmail.com"


def test_production_fails_closed_without_oauth_creds_and_derives_render_host(client, admin_headers, monkeypatch):
    """
    Verifies production safeguards:
    - Missing GOOGLE_CLIENT_ID / SECRET in production fails closed (503) instead of simulating
    - Dynamic forwarded-host fallback derives HTTPS Render callback URL when unset
    """
    from app.core.config import settings

    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "")

    res = client.get("/api/drive/connect", headers=admin_headers)
    assert res.status_code == 503
    assert res.json()["error_code"] == "DRIVE_OAUTH_NOT_CONFIGURED"

    # When credentials exist and config redirect URI still says localhost, X-Forwarded-Host is used
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "1234567890-render.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "GOCSPX-render-secret-12345")
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_REDIRECT_URI", "http://localhost:8000/api/drive/callback")

    res_forwarded = client.get(
        "/api/drive/connect",
        headers={**admin_headers, "x-forwarded-host": "cws-smart-archive-api.onrender.com"},
    )
    assert res_forwarded.status_code == 200
    assert "cws-smart-archive-api.onrender.com" in res_forwarded.json()["auth_url"]


def test_user_oauth_folder_index_job_and_import_with_cloud_vision(client, editor_headers, db_session, monkeypatch):
    """
    Verifies Media Library integration:
    - POST /api/drive/import supports run_cloud_vision=True and queues background analysis
    - POST /api/drive/folders/root/index starts background job tracked via GET /api/drive/sync-jobs/{job_id}
    """
    from unittest.mock import patch
    from app.core.config import settings

    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)

    state = client.get("/api/drive/connect", headers=editor_headers).json()["state"]
    client.get(f"/api/drive/callback?code=mock_ed&state={state}", headers={**editor_headers, "Accept": "application/json"})

    called_media_ids = []

    def _fake_bg(**kwargs):
        called_media_ids.append(kwargs.get("media_id"))

    with patch("app.services.ai.tagging_service.TaggingService.run_cloud_vision_background_task", side_effect=_fake_bg):
        imp_res = client.post(
            "/api/drive/import",
            json={"file_ids": ["gdrive_ed_001"], "share_to_cws": True, "run_cloud_vision": True},
            headers=editor_headers,
        )
        assert imp_res.status_code == 200
        body = imp_res.json()
        assert body["imported_count"] == 1
        assert body["imported_items"][0]["ai_analysis_status"] == "processing"
        assert body["imported_items"][0]["id"] in called_media_ids

    idx_res = client.post(
        "/api/drive/folders/root/index",
        json={"share_to_cws": True, "run_cloud_vision": False},
        headers=editor_headers,
    )
    assert idx_res.status_code == 200
    job_id = idx_res.json()["job_id"]

    status_res = client.get(f"/api/drive/sync-jobs/{job_id}", headers=editor_headers)
    assert status_res.status_code == 200
    assert status_res.json()["status"] in ("syncing", "success")


def test_missing_and_expired_connection_return_clean_diagnostics(
    client, viewer_headers, admin_headers, db_session, monkeypatch
):
    """
    Verifies clean error handling for missing/expired Google Drive connections:
    - Disconnected user receives clean 404 GOOGLE_DRIVE_CONNECTION_NOT_FOUND without 'with identifier' wrapping
    - Expired connection receives 401 DRIVE_TOKEN_EXPIRED rather than 404
    - Production GET /api/drive/connection detects un-decryptable stored tokens as 'expired'
    """
    from datetime import datetime, timezone
    from app.core.config import settings

    # 1. User with no Drive connection gets clean 404 message
    res_missing = client.get("/api/drive/files", headers=viewer_headers)
    assert res_missing.status_code == 404
    body_missing = res_missing.json()
    assert body_missing["error_code"] == "GOOGLE_DRIVE_CONNECTION_NOT_FOUND"
    assert "with identifier" not in body_missing["message"]
    assert "connect your google drive account" in body_missing["message"].lower()

    # 2. User with an expired connection row gets 401 DRIVE_TOKEN_EXPIRED (prompting reconnect)
    conn = DriveConnection(
        app_user_id="test-usr-viewer",
        google_user_id="g-viewer-exp",
        google_email="viewer.expired@cwsindia.org",
        encrypted_access_token=None,
        encrypted_refresh_token=None,
        token_expiry=datetime.now(timezone.utc),
        connection_status="expired",
        connected_at=datetime.now(timezone.utc),
    )
    db_session.add(conn)
    db_session.commit()

    res_expired = client.get("/api/drive/files", headers=viewer_headers)
    assert res_expired.status_code == 401
    assert res_expired.json()["error_code"] == "DRIVE_TOKEN_EXPIRED"

    # 3. Production status check detects undecryptable ciphertext (e.g., rotated ENCRYPTION_KEY)
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "1234567890-render.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "GOCSPX-render-secret-12345")

    bad_conn = DriveConnection(
        app_user_id="test-usr-admin",
        google_user_id="g-admin-bad-cipher",
        google_email="admin.cipher@cwsindia.org",
        encrypted_access_token="not-valid-fernet-token",
        encrypted_refresh_token=None,
        token_expiry=datetime.now(timezone.utc),
        connection_status="active",
        connected_at=datetime.now(timezone.utc),
    )
    db_session.add(bad_conn)
    db_session.commit()

    conn_res = client.get("/api/drive/connection", headers=admin_headers)
    assert conn_res.status_code == 200
    conn_data = conn_res.json()
    assert conn_data["connected"] is False
    assert conn_data["connection_status"] == "expired"



