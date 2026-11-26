from unittest.mock import MagicMock, patch
import httplib2
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.models.media import Media


def _make_http_error(status_code: int, reason: str, message: str) -> HttpError:
    resp = httplib2.Response({"status": str(status_code)})
    body = f'{{"error": {{"code": {status_code}, "message": "{message}", "errors": [{{"reason": "{reason}", "message": "{message}"}}]}}}}'.encode("utf-8")
    return HttpError(resp=resp, content=body)


def test_drive_status_never_exposes_api_key_and_reports_honest_oauth_state(
    client, viewer_headers, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyTestFakeKeyValue1234567890")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "")

    res = client.get("/api/drive/status", headers=viewer_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["api_key_configured"] is True
    assert data["public_drive_access_available"] is True
    assert data["oauth_configured"] is False
    assert data["private_drive_access_available"] is False
    assert data["user_connected"] is False
    assert "AIzaSy" not in res.text
    assert "image/tiff" in data["supported_image_mime_types"]
    assert "image/heic" in data["supported_image_mime_types"]


def test_missing_api_key_fails_clearly(client, viewer_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "")
    res = client.get("/api/drive/public/folders/1AbCdEfGhIjKlMnOp", headers=viewer_headers)
    assert res.status_code == 503
    assert res.json()["error_code"] == "DRIVE_NOT_CONFIGURED"


def test_invalid_api_key_mapped_cleanly(client, viewer_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyInvalidKey123456789012345")
    mock_service = MagicMock()
    mock_service.files().list().execute.side_effect = _make_http_error(
        400, "keyInvalid", "API key not valid. Please pass a valid API key."
    )

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        res = client.get("/api/drive/public/folders/1AbCdEfGhIjKlMnOp", headers=viewer_headers)
        assert res.status_code == 503
        assert res.json()["error_code"] == "DRIVE_API_KEY_INVALID"
        assert "AIzaSy" not in res.text


def test_permission_denied_and_not_found_mapped_cleanly(client, viewer_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidTestKey123456789012")
    mock_service = MagicMock()
    mock_service.files().list().execute.side_effect = _make_http_error(
        403, "insufficientFilePermissions", "The user does not have sufficient permissions for this file."
    )

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        res = client.get("/api/drive/public/folders/1PrivateFolderId123", headers=viewer_headers)
        assert res.status_code == 403
        assert res.json()["error_code"] == "DRIVE_PERMISSION_DENIED"

    mock_service.files().list().execute.side_effect = _make_http_error(
        404, "notFound", "File not found."
    )
    with patch("googleapiclient.discovery.build", return_value=mock_service):
        res = client.get("/api/drive/public/folders/1MissingFolderId123", headers=viewer_headers)
        assert res.status_code == 404
        assert res.json()["error_code"] == "DRIVE_RESOURCE_NOT_FOUND"


def test_quota_exceeded_mapped_to_429(client, viewer_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidTestKey123456789012")
    mock_service = MagicMock()
    mock_service.files().list().execute.side_effect = _make_http_error(
        403, "rateLimitExceeded", "Rate Limit Exceeded"
    )

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        res = client.get("/api/drive/public/folders/1PublicFolderId123", headers=viewer_headers)
        assert res.status_code == 429
        assert res.json()["error_code"] == "DRIVE_QUOTA_EXCEEDED"


def test_public_folder_pagination_and_mime_filtering(client, viewer_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidTestKey123456789012")
    mock_service = MagicMock()
    mock_service.files().list().execute.return_value = {
        "nextPageToken": "next-page-token-abc",
        "files": [
            {
                "id": "pub_img_001",
                "name": "tiger_bandipur.heic",
                "mimeType": "image/heic",
                "size": "2048576",
                "webViewLink": "https://drive.google.com/file/d/pub_img_001/view",
                "thumbnailLink": "https://lh3.googleusercontent.com/thumb1",
                "createdTime": "2026-11-01T10:00:00Z",
                "modifiedTime": "2026-11-02T12:00:00Z",
                "parents": ["1PublicFolderId123"],
            }
        ],
    }
    mock_service.files().get().execute.return_value = {
        "id": "1PublicFolderId123",
        "name": "Public Wildlife Photos",
        "mimeType": "application/vnd.google-apps.folder",
    }

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        res = client.get(
            "/api/drive/public/folders/1PublicFolderId123?mime_filter=image&page_size=25&page_token=prev-tok",
            headers=viewer_headers,
        )
        assert res.status_code == 200
        body = res.json()
        assert body["next_page_token"] == "next-page-token-abc"
        assert body["current_folder"]["name"] == "Public Wildlife Photos"
        assert len(body["files"]) == 1
        assert body["files"][0]["id"] == "pub_img_001"
        assert body["files"][0]["mimeType"] == "image/heic"


def test_public_import_duplicate_detection_validation_and_rbac(
    client, viewer_headers, editor_headers, db_session, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidTestKey123456789012")

    # Unauthenticated blocked
    unauth = client.post("/api/drive/public/import", json={"file_ids": ["pub_img_001"]})
    assert unauth.status_code == 401

    # Viewer RBAC blocked
    forbidden = client.post(
        "/api/drive/public/import",
        json={"file_ids": ["pub_img_001"]},
        headers=viewer_headers,
    )
    assert forbidden.status_code == 403

    mock_service = MagicMock()

    def _get_side_effect(*args, **kwargs):
        file_id = kwargs.get("fileId")
        mock_exec = MagicMock()
        if file_id == "pub_img_valid":
            mock_exec.execute.return_value = {
                "id": "pub_img_valid",
                "name": "leopard.tiff",
                "mimeType": "image/tiff",
                "size": "4096000",
                "webViewLink": "https://drive.google.com/file/d/pub_img_valid/view",
                "thumbnailLink": "https://lh3.googleusercontent.com/thumb_valid",
                "createdTime": "2026-11-01T10:00:00Z",
                "modifiedTime": "2026-11-02T12:00:00Z",
            }
        elif file_id == "pub_pdf_invalid":
            mock_exec.execute.return_value = {
                "id": "pub_pdf_invalid",
                "name": "report.pdf",
                "mimeType": "application/pdf",
                "size": "102400",
            }
        elif file_id == "pub_oversized":
            mock_exec.execute.return_value = {
                "id": "pub_oversized",
                "name": "huge.png",
                "mimeType": "image/png",
                "size": str(60 * 1024 * 1024),
            }
        else:
            mock_exec.execute.side_effect = _make_http_error(404, "notFound", "File not found.")
        return mock_exec

    mock_service.files().get.side_effect = _get_side_effect

    with patch("googleapiclient.discovery.build", return_value=mock_service):
        res = client.post(
            "/api/drive/public/import",
            json={
                "file_ids": ["pub_img_valid", "pub_pdf_invalid", "pub_oversized", "pub_missing"],
                "share_to_cws": True,
            },
            headers=editor_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["imported_count"] == 1
        assert data["skipped_count"] == 3
        assert data["imported_items"][0]["drive_file_id"] == "pub_img_valid"
        assert data["imported_items"][0]["ai_analysis_status"] == "not_analyzed"

        # Verify persisted media record has no fabricated AI data
        media_row = db_session.query(Media).filter(Media.drive_file_id == "pub_img_valid").first()
        assert media_row is not None
        assert media_row.mime_type == "image/tiff"
        assert media_row.file_size_bytes == 4096000
        assert media_row.ai_analysis_status == "not_analyzed"
        assert media_row.species_common is None

        # Duplicate re-import must be skipped
        dup_res = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["pub_img_valid"]},
            headers=editor_headers,
        )
        assert dup_res.status_code == 200
        dup_data = dup_res.json()
        assert dup_data["imported_count"] == 0
        assert dup_data["skipped_count"] == 1
        assert "Already imported" in dup_data["skipped_items"][0]["reason"]
