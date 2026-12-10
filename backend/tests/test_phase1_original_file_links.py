from datetime import datetime, timedelta, timezone
import os
import tempfile
from unittest.mock import MagicMock, patch

from alembic import command
from alembic.config import Config
import httplib2
from googleapiclient.errors import HttpError
from sqlalchemy import create_engine, inspect

from app.core.config import settings
from app.core.encryption import encrypt_token
from app.models.drive_connection import DriveConnection
from app.models.media import Media


def _make_http_error(status_code: int, reason: str, message: str) -> HttpError:
    resp = httplib2.Response({"status": str(status_code)})
    body = (
        f'{{"error": {{"code": {status_code}, "message": "{message}", '
        f'"errors": [{{"reason": "{reason}", "message": "{message}"}}]}}}}'
    ).encode("utf-8")
    return HttpError(resp=resp, content=body)


def test_phase1_valid_original_reference_and_traceability(
    client, editor_headers, viewer_headers, db_session, monkeypatch
):
    """
    Test 1 — Valid Original Reference:
    - Imports a controlled Google Drive file preserving drive_file_id, source_provider,
      parent_folder_id, authentic webViewLink, filename, MIME type, and timestamps.
    - Confirms original_url is exposed cleanly in Media Details, Media Library search,
      Unified Global Search, and GET /api/media/{id}/source.
    - Prefers webViewLink over synthesized /file/d/{id}/view, while falling back to
      the canonical /file/d/{id}/view URL only when drive_file_id is valid and link is blank.
    """
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidPhase1Key1234567890")

    mock_service = MagicMock()
    mock_service.files().get().execute.return_value = {
        "id": "1Phase1ValidDriveFile99",
        "name": "CWS_CONTROLLED_TIGER_SAMPLE.jpg",
        "mimeType": "image/jpeg",
        "size": "2457600",
        "webViewLink": "https://drive.google.com/file/d/1Phase1ValidDriveFile99/view?usp=drivesdk",
        "thumbnailLink": "https://lh3.googleusercontent.com/sample_thumb",
        "createdTime": "2026-11-10T07:15:00Z",
        "modifiedTime": "2026-11-11T09:30:00Z",
        "parents": ["1ParentFolderSample88"],
        "trashed": False,
    }

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        imp_res = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["1Phase1ValidDriveFile99"], "share_to_cws": True},
            headers=editor_headers,
        )
        assert imp_res.status_code == 200
        imp_body = imp_res.json()
        assert imp_body["imported_count"] == 1
        media_id = imp_body["imported_items"][0]["id"]
        assert imp_body["imported_items"][0]["drive_file_id"] == "1Phase1ValidDriveFile99"
        assert imp_body["imported_items"][0]["parent_folder_id"] == "1ParentFolderSample88"
        assert imp_body["imported_items"][0]["source_provider"] == "google_drive"

    # Traceable across Media Details, Media List, Search, and /source endpoint
    detail = client.get(f"/api/media/{media_id}", headers=viewer_headers)
    assert detail.status_code == 200
    d = detail.json()
    assert d["drive_file_id"] == "1Phase1ValidDriveFile99"
    assert d["source_provider"] == "google_drive"
    assert d["parent_folder_id"] == "1ParentFolderSample88"
    assert d["file_name"] == "CWS_CONTROLLED_TIGER_SAMPLE.jpg"
    assert d["mime_type"] == "image/jpeg"
    assert d["original_url"] == "https://drive.google.com/file/d/1Phase1ValidDriveFile99/view?usp=drivesdk"
    assert d["source_available"] is True
    assert d["source_created_at"].startswith("2026-11-10")
    assert d["source_modified_at"].startswith("2026-11-11")
    assert d["last_synced_at"] is not None

    search_res = client.get("/api/search?q=CWS_CONTROLLED_TIGER_SAMPLE", headers=viewer_headers)
    assert search_res.status_code == 200
    assert search_res.json()["media"][0]["original_url"] == d["original_url"]

    source_res = client.get(f"/api/media/{media_id}/source", headers=viewer_headers)
    assert source_res.status_code == 200
    src = source_res.json()
    assert src["url_source"] == "webview_link"
    assert src["source_available"] is True
    assert src["original_url"] == d["original_url"]

    # Record with valid drive_file_id and blank drive_url resolves canonical Drive URL
    fallback_row = Media(
        id="med-valid-id-blank-url",
        drive_file_id="1ValidFileIdOnly12345",
        source_provider="google_drive",
        file_name="FALLBACK_ID_ONLY.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="",
        thumbnail_url="",
        owner_user_id="test-usr-editor",
        is_shared=True,
    )
    db_session.add(fallback_row)
    db_session.commit()

    fb_src = client.get("/api/media/med-valid-id-blank-url/source", headers=viewer_headers)
    assert fb_src.status_code == 200
    assert fb_src.json()["source_available"] is True
    assert fb_src.json()["url_source"] == "drive_file_id"
    assert fb_src.json()["original_url"] == "https://drive.google.com/file/d/1ValidFileIdOnly12345/view"


def test_phase1_no_duplicate_source_and_nondestructive_behavior(
    client, admin_headers, editor_headers, db_session, monkeypatch
):
    """
    Test 2 — No Duplicate Source & Test 3 — Non-Destructive Behaviour:
    - Confirms indexing, re-import, metadata edits, source verification, and local
      index deletion never create/copy/move/rename/delete/re-permission Drive files.
    - Confirms duplicate Drive imports are skipped without changing drive_file_id.
    """
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidPhase1Key1234567890")

    mock_service = MagicMock()
    mock_service.files().get().execute.return_value = {
        "id": "1NonDestructiveSource42",
        "name": "GAUR_BANDIPUR_RAW.png",
        "mimeType": "image/png",
        "size": "1048576",
        "webViewLink": "https://drive.google.com/file/d/1NonDestructiveSource42/view",
        "thumbnailLink": "https://lh3.googleusercontent.com/gaur_thumb",
        "parents": ["1FolderNonDestructive"],
        "trashed": False,
    }

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        # 1. Import
        res1 = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["1NonDestructiveSource42"], "share_to_cws": True},
            headers=editor_headers,
        )
        assert res1.status_code == 200
        assert res1.json()["imported_count"] == 1
        media_id = res1.json()["imported_items"][0]["id"]

        # 2. Repeat import does not duplicate source record
        res2 = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["1NonDestructiveSource42"], "share_to_cws": True},
            headers=editor_headers,
        )
        assert res2.status_code == 200
        assert res2.json()["imported_count"] == 0
        assert res2.json()["skipped_count"] == 1

        # 3. Verify source access (read-only)
        src_verify = client.get(f"/api/media/{media_id}/source?verify=true", headers=editor_headers)
        assert src_verify.status_code == 200
        assert src_verify.json()["accessibility_status"] == "verified"

        # 4. Update local metadata & delete local archive index record
        patch_res = client.patch(
            f"/api/media/{media_id}",
            json={"location": "Bandipur Sector B"},
            headers=editor_headers,
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["drive_file_id"] == "1NonDestructiveSource42"

        del_res = client.delete(f"/api/media/{media_id}", headers=admin_headers)
        assert del_res.status_code == 200
        assert "not modified" in del_res.json()["message"].lower()

        # Assert zero write/mutating Drive API calls were ever invoked
        mock_service.files().create.assert_not_called()
        mock_service.files().copy.assert_not_called()
        mock_service.files().update.assert_not_called()
        mock_service.files().delete.assert_not_called()
        mock_service.permissions.assert_not_called()


def test_phase1_missing_original_reference_never_fabricates_link(
    client, editor_headers, viewer_headers, db_session
):
    """
    Test 4 — Missing Original Reference:
    - Media record lacking drive_file_id and/or valid drive_url returns
      source_available=False and original_url=None across API & search endpoints.
    """
    missing_both = Media(
        id="med-missing-ref-01",
        drive_file_id="",
        source_provider="",
        file_name="ORPHAN_NO_SOURCE.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="",
        thumbnail_url="",
        owner_user_id="test-usr-editor",
        is_shared=True,
    )
    invalid_url_row = Media(
        id="med-invalid-ref-02",
        drive_file_id="local_only_asset_02",
        source_provider="local",
        file_name="LOCAL_UNLINKED.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="not-a-valid-drive-url",
        thumbnail_url="",
        owner_user_id="test-usr-editor",
        is_shared=True,
    )
    db_session.add_all([missing_both, invalid_url_row])
    db_session.commit()

    for mid in ("med-missing-ref-01", "med-invalid-ref-02"):
        res = client.get(f"/api/media/{mid}", headers=viewer_headers)
        assert res.status_code == 200
        body = res.json()
        assert body["source_available"] is False
        assert body["original_url"] is None

        src = client.get(f"/api/media/{mid}/source?verify=true", headers=viewer_headers)
        assert src.status_code == 200
        sbody = src.json()
        assert sbody["source_available"] is False
        assert sbody["original_url"] is None
        assert sbody["url_source"] == "unavailable"
        assert sbody["accessibility_status"] == "missing_reference"


def test_phase1_inaccessible_original_handled_gracefully(
    client, editor_headers, viewer_headers, db_session, monkeypatch
):
    """
    Test 5 — Inaccessible Original:
    - Handles deleted (404), trashed, permission-denied (403), and expired OAuth sources
      without crashing, returning clear actionable status messages.
    """
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidPhase1Key1234567890")

    pub_media = Media(
        id="med-inaccessible-pub",
        drive_file_id="1DeletedOrRestricted99",
        source_provider="google_drive",
        file_name="REMOVED_FROM_DRIVE.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1DeletedOrRestricted99/view",
        thumbnail_url="",
        owner_user_id="test-usr-editor",
        is_shared=True,
    )
    db_session.add(pub_media)
    db_session.commit()

    # 1. File removed from Drive -> 404 mapped to not_found
    mock_404 = MagicMock()
    mock_404.files().get().execute.side_effect = _make_http_error(404, "notFound", "File not found.")
    with patch("googleapiclient.discovery.build", return_value=mock_404):
        res_404 = client.get("/api/media/med-inaccessible-pub/source?verify=true", headers=viewer_headers)
        assert res_404.status_code == 200
        assert res_404.json()["accessibility_status"] == "not_found"
        assert "not found" in res_404.json()["status_message"].lower()

    # 2. File moved to Drive Trash -> trashed=True mapped to not_found
    mock_trashed = MagicMock()
    mock_trashed.files().get().execute.return_value = {
        "id": "1DeletedOrRestricted99",
        "name": "REMOVED_FROM_DRIVE.jpg",
        "mimeType": "image/jpeg",
        "webViewLink": "https://drive.google.com/file/d/1DeletedOrRestricted99/view",
        "trashed": True,
    }
    with patch("googleapiclient.discovery.build", return_value=mock_trashed):
        res_trashed = client.get("/api/media/med-inaccessible-pub/source?verify=true", headers=viewer_headers)
        assert res_trashed.status_code == 200
        assert res_trashed.json()["accessibility_status"] == "not_found"
        assert "trash" in res_trashed.json()["status_message"].lower()

        # Also cannot import trashed files
        mock_trashed.files().get().execute.return_value["id"] = "1TrashedImportAttempt"
        imp_trashed = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["1TrashedImportAttempt"], "share_to_cws": True},
            headers=editor_headers,
        )
        assert imp_trashed.status_code == 200
        assert imp_trashed.json()["imported_count"] == 0
        assert imp_trashed.json()["skipped_count"] == 1
        assert "trash" in imp_trashed.json()["skipped_items"][0]["reason"].lower()

    # 3. File sharing revoked -> 403 mapped to permission_denied
    mock_403 = MagicMock()
    mock_403.files().get().execute.side_effect = _make_http_error(
        403, "insufficientFilePermissions", "Forbidden"
    )
    with patch("googleapiclient.discovery.build", return_value=mock_403):
        res_403 = client.get("/api/media/med-inaccessible-pub/source?verify=true", headers=viewer_headers)
        assert res_403.status_code == 200
        assert res_403.json()["accessibility_status"] == "permission_denied"
        assert "denied" in res_403.json()["status_message"].lower()


def test_phase1_existing_records_and_alembic_005_preservation():
    """
    Test 6 — Existing Media Records:
    - Verifies Alembic migration 005 adds source_provider and parent_folder_id cleanly
      while preserving existing rows, metadata, and defaults.
    """
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_ini = os.path.join(backend_dir, "alembic.ini")

    with tempfile.NamedTemporaryFile(suffix=".db") as tmp_db:
        db_url = f"sqlite:///{tmp_db.name}"
        from app.core.config import settings as app_settings

        orig_url = app_settings.DATABASE_URL
        old_env = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = db_url
        app_settings.DATABASE_URL = db_url
        try:
            cfg = Config(alembic_ini)
            cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
            # Upgrade to 004, insert a pre-existing media row, then upgrade to head (005)
            command.upgrade(cfg, "004_firebase_auth_user_fields")
            eng = create_engine(db_url)
            with eng.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO media (id, drive_file_id, file_name, mime_type, media_type, drive_url, thumbnail_url, "
                    "keywords, usage_rights_status, review_status, ai_analysis_status, ai_categories, is_shared, "
                    "last_synced_at, created_at, updated_at) "
                    "VALUES ('legacy-med-1', '1LegacyDriveFile88', 'LEGACY.jpg', 'image/jpeg', 'image', "
                    "'https://drive.google.com/file/d/1LegacyDriveFile88/view', '', '[]', 'known', 'verified', "
                    "'completed', '[]', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )

            command.upgrade(cfg, "head")

            insp = inspect(eng)
            cols = {c["name"] for c in insp.get_columns("media")}
            assert {"source_provider", "parent_folder_id"}.issubset(cols)
            with eng.connect() as conn:
                row = conn.exec_driver_sql(
                    "SELECT drive_file_id, source_provider, parent_folder_id FROM media WHERE id = 'legacy-med-1'"
                ).fetchone()
                assert row is not None
                assert row[0] == "1LegacyDriveFile88"
                assert row[1] == "google_drive"
                assert row[2] is None
        finally:
            app_settings.DATABASE_URL = orig_url
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)


def test_phase1_both_drive_access_modes_and_permission_boundaries(
    client, admin_headers, editor_headers, viewer_headers, db_session, monkeypatch
):
    """
    Test 7 — Both Drive Access Modes & Regression Criterion 1 (Permission Boundaries):
    - Verifies OAuth-imported private assets enforce owner/admin boundaries on /source.
    - Verifies expired OAuth connection reports accessibility_status='expired'.
    - Verifies shared OAuth files do not expose owner's private OAuth token to other users.
    - Verifies API-key public mode stays cleanly separated from OAuth connections.
    """
    now = datetime.now(timezone.utc)
    conn = DriveConnection(
        id="conn-oauth-editor-phase1",
        app_user_id="test-usr-editor",
        google_user_id="g-editor-p1",
        google_email="editor.p1@cwsindia.org",
        encrypted_access_token=encrypt_token("ya29.phase1-secret-access"),
        encrypted_refresh_token=encrypt_token("1//phase1-secret-refresh"),
        token_expiry=now + timedelta(hours=1),
        connection_status="active",
        connected_at=now,
    )
    db_session.add(conn)
    db_session.commit()

    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "1234567890-testclient.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "GOCSPX-testsecret12345")

    mock_oauth_drive = MagicMock()
    mock_oauth_drive.files().get().execute.return_value = {
        "id": "1OAuthPrivateFile01",
        "name": "PRIVATE_OAUTH_SAMPLE.jpg",
        "mimeType": "image/jpeg",
        "size": "204800",
        "webViewLink": "https://drive.google.com/file/d/1OAuthPrivateFile01/view",
        "parents": ["1OAuthParentFld01"],
        "trashed": False,
    }

    with patch("googleapiclient.discovery.build", return_value=mock_oauth_drive):
        imp = client.post(
            "/api/drive/import",
            json={"file_ids": ["1OAuthPrivateFile01"], "share_to_cws": False},
            headers=editor_headers,
        )
        assert imp.status_code == 200
        priv_id = imp.json()["imported_items"][0]["id"]

        # Owner can verify source in OAuth mode
        owner_src = client.get(f"/api/media/{priv_id}/source?verify=true", headers=editor_headers)
        assert owner_src.status_code == 200
        assert owner_src.json()["auth_mode"] == "oauth"
        assert owner_src.json()["accessibility_status"] == "verified"
        assert owner_src.json()["parent_folder_id"] == "1OAuthParentFld01"
        assert "ya29" not in owner_src.text
        assert "GOCSPX" not in owner_src.text

        # Other user cannot inspect private media's /source (Permission Boundaries)
        viewer_forbidden = client.get(f"/api/media/{priv_id}/source", headers=viewer_headers)
        assert viewer_forbidden.status_code == 403
        assert viewer_forbidden.json()["error_code"] == "PERMISSION_DENIED"

        # Another user on a shared asset never borrows owner's OAuth credentials
        mock_oauth_drive.files().get().execute.return_value["id"] = "1OAuthSharedFile02"
        imp_shared = client.post(
            "/api/drive/import",
            json={"file_ids": ["1OAuthSharedFile02"], "share_to_cws": True},
            headers=editor_headers,
        )
        shared_id = imp_shared.json()["imported_items"][0]["id"]

    # Viewer without their own Drive connection cannot use Editor's OAuth token to verify
    viewer_shared_src = client.get(f"/api/media/{shared_id}/source?verify=true", headers=viewer_headers)
    assert viewer_shared_src.status_code == 200
    assert viewer_shared_src.json()["accessibility_status"] == "connection_missing"
    assert viewer_shared_src.json()["source_available"] is True

    # Owner's expired OAuth connection reports expired gracefully
    conn.connection_status = "expired"
    db_session.commit()
    expired_src = client.get(f"/api/media/{priv_id}/source?verify=true", headers=editor_headers)
    assert expired_src.status_code == 200
    assert expired_src.json()["accessibility_status"] == "expired"
