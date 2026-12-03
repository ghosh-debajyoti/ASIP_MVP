import json
import struct
import zlib
from unittest.mock import MagicMock, patch
import httplib2
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.models.media import Media


def _make_png_bytes(width: int = 8, height: int = 8) -> bytes:
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)
        for x in range(width):
            raw_rows.extend([(x * 29 + y * 13) % 256, (x * 17 + y * 43) % 256, (x * 11 + y * 37) % 256])

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows))
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def _create_media(client, editor_headers, drive_id: str, usage_rights: str = "known") -> str:
    res = client.post(
        "/api/media",
        json={
            "drive_file_id": drive_id,
            "file_name": f"{drive_id}.png",
            "mime_type": "image/png",
            "media_type": "image",
            "drive_url": f"https://drive.google.com/file/d/{drive_id}/view",
            "thumbnail_url": f"https://lh3.googleusercontent.com/thumb/{drive_id}",
            "usage_rights_status": usage_rights,
        },
        headers=editor_headers,
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_cloud_vision_status_and_missing_or_disabled_key(client, viewer_headers, editor_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)

    status_res = client.get("/api/ai/cloud-vision/status", headers=viewer_headers)
    assert status_res.status_code == 200
    body = status_res.json()
    assert body["enabled"] is True
    assert body["api_key_configured"] is True
    assert body["features"]["labels"] is True
    assert body["features"]["objects"] is True
    assert body["monthly_request_limit"] == 900
    assert "AIzaSy" not in status_res.text

    media_id = _create_media(client, editor_headers, "cv-missing-key-01")
    png_bytes = _make_png_bytes()

    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "")
    missing_res = client.post(
        f"/api/ai/cloud-vision/analyze/{media_id}",
        files={"file": ("photo.png", png_bytes, "image/png")},
        headers=editor_headers,
    )
    assert missing_res.status_code == 503
    assert missing_res.json()["error_code"] == "AI_PROVIDER_CONFIGURATION_ERROR"

    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", False)
    disabled_res = client.post(
        f"/api/ai/cloud-vision/analyze/{media_id}",
        files={"file": ("photo.png", png_bytes, "image/png")},
        headers=editor_headers,
    )
    assert disabled_res.status_code == 503
    assert disabled_res.json()["error_code"] == "AI_PROVIDER_CONFIGURATION_ERROR"


def test_cloud_vision_full_feature_parsing_persistence_and_duplicate_skip(
    client, editor_headers, viewer_headers, db_session, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)

    media_id = _create_media(client, editor_headers, "cv-full-01")
    png_bytes = _make_png_bytes()

    api_payload = {
        "responses": [
            {
                "labelAnnotations": [
                    {"description": "Felidae", "score": 0.94, "topicality": 0.94},
                    {"description": "Carnivore", "score": 0.88, "topicality": 0.88},
                ],
                "localizedObjectAnnotations": [
                    {
                        "name": "Animal",
                        "score": 0.91,
                        "boundingPoly": {
                            "normalizedVertices": [
                                {"x": 0.1, "y": 0.2},
                                {"x": 0.8, "y": 0.2},
                                {"x": 0.8, "y": 0.9},
                                {"x": 0.1, "y": 0.9},
                            ]
                        },
                    }
                ],
                "imagePropertiesAnnotation": {
                    "dominantColors": {
                        "colors": [
                            {"color": {"red": 34, "green": 85, "blue": 40}, "score": 0.42, "pixelFraction": 0.35}
                        ]
                    }
                },
                "fullTextAnnotation": {"text": "CAM-TRAP-04 2026-11-12"},
            }
        ]
    }

    calls = {"count": 0, "headers_seen": []}

    class FakeResp:
        status_code = 200
        text = json.dumps(api_payload)

        def json(self):
            return api_payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, headers=None, json=None):
            calls["count"] += 1
            calls["headers_seen"].append(headers or {})
            return FakeResp()

    with patch("app.services.ai.vision_service.httpx.Client", FakeClient):
        res = client.post(
            f"/api/ai/cloud-vision/analyze/{media_id}?enable_properties=true&enable_ocr=true",
            files={"file": ("cam_trap.png", png_bytes, "image/png")},
            headers=editor_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["ai_model"] == "google-cloud-vision-v1"
        assert data["ai_analysis_status"] == "completed"
        assert data["species_common"] is None
        assert len(data["verified_tags"]) == 0
        assert all(t["status"] == "suggested" for t in data["detailed_tags"])
        assert "Felidae" in data["ai_suggested_tags"]
        assert "Animal" in data["ai_suggested_tags"]

        cv_meta = data["ai_wildlife_metadata"]["cloud_vision"]
        assert cv_meta["labels"][0]["confidence"] == 0.94
        assert cv_meta["objects"][0]["bounding_box"][0] == {"x": 0.1, "y": 0.2}
        assert cv_meta["dominant_colors"][0]["hex"] == "#225528"
        assert cv_meta["extracted_text"] == "CAM-TRAP-04 2026-11-12"
        assert calls["headers_seen"][0]["X-Goog-Api-Key"] == "AIzaSyTestCloudVisionKey123456"

        # Verify duplicate request with unchanged image & features skips external API call
        dup_res = client.post(
            f"/api/ai/cloud-vision/analyze/{media_id}?enable_properties=true&enable_ocr=true",
            files={"file": ("cam_trap.png", png_bytes, "image/png")},
            headers=editor_headers,
        )
        assert dup_res.status_code == 200
        assert calls["count"] == 1

    # Usage tracking reflects 1 request and 4 feature units
    usage = client.get("/api/ai/cloud-vision/status", headers=viewer_headers).json()
    assert usage["monthly_requests_used"] == 1
    assert usage["monthly_feature_units_used"] == 4


def test_cloud_vision_budget_limit_quota_retry_and_restricted_media(client, editor_headers, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MAX_RETRIES", 1)
    monkeypatch.setattr(settings, "CLOUD_VISION_RETRY_BACKOFF_SECONDS", 0.0)

    # 1. Restricted media must fail cleanly before any external call
    restricted_id = _create_media(client, editor_headers, "cv-restricted-01", usage_rights="restricted")
    png_bytes = _make_png_bytes()
    restricted_res = client.post(
        f"/api/ai/cloud-vision/analyze/{restricted_id}",
        files={"file": ("secret.png", png_bytes, "image/png")},
        headers=editor_headers,
    )
    assert restricted_res.status_code == 422

    # 2. Monthly budget limit blocks escalation to paid usage
    media_id = _create_media(client, editor_headers, "cv-budget-01")
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 1)
    limit_res = client.post(
        f"/api/ai/cloud-vision/analyze/{media_id}",
        files={"file": ("photo.png", png_bytes, "image/png")},
        headers=editor_headers,
    )
    assert limit_res.status_code == 429
    assert limit_res.json()["error_code"] == "CLOUD_VISION_MONTHLY_LIMIT_REACHED"

    # 3. Upstream 429 quota error triggers bounded retry and records failure on Media
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)
    attempts = {"n": 0}

    class QuotaResp:
        status_code = 429
        text = '{"error": {"message": "Quota exceeded"}}'

        def json(self):
            return {"error": {"message": "Quota exceeded"}}

    class QuotaClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            attempts["n"] += 1
            return QuotaResp()

    with patch("app.services.ai.vision_service.httpx.Client", QuotaClient):
        quota_res = client.post(
            f"/api/ai/cloud-vision/analyze/{media_id}",
            files={"file": ("photo.png", png_bytes, "image/png")},
            headers=editor_headers,
        )
        assert quota_res.status_code == 429
        assert attempts["n"] == 2  # 1 initial + 1 retry


def test_cloud_vision_drive_pipeline_integration_and_private_drive_protection(
    client, editor_headers, db_session, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyTestDriveKey1234567890")
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)

    png_bytes = _make_png_bytes()

    # Mock Drive v3 metadata + get_media byte download for public file + 403 for private file
    mock_drive_service = MagicMock()

    def _drive_get_side_effect(*args, **kwargs):
        fid = kwargs.get("fileId")
        mock_exec = MagicMock()
        if fid == "drv_cv_public_01":
            mock_exec.execute.return_value = {
                "id": "drv_cv_public_01",
                "name": "bird_watch.png",
                "mimeType": "image/png",
                "size": str(len(png_bytes)),
                "webViewLink": "https://drive.google.com/file/d/drv_cv_public_01/view",
            }
        else:
            resp = httplib2.Response({"status": "403"})
            body = b'{"error": {"code": 403, "message": "Forbidden", "errors": [{"reason": "insufficientFilePermissions"}]}}'
            mock_exec.execute.side_effect = HttpError(resp=resp, content=body)
        return mock_exec

    mock_drive_service.files().get.side_effect = _drive_get_side_effect
    mock_drive_service.files().get_media().execute.return_value = png_bytes

    cv_payload = {
        "responses": [
            {
                "labelAnnotations": [{"description": "Bird", "score": 0.96, "topicality": 0.96}],
                "localizedObjectAnnotations": [],
            }
        ]
    }

    class FakeCVResp:
        status_code = 200
        text = json.dumps(cv_payload)

        def json(self):
            return cv_payload

    class FakeCVClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            return FakeCVResp()

    with patch("googleapiclient.discovery.build", return_value=mock_drive_service), \
         patch("app.services.ai.vision_service.httpx.Client", FakeCVClient):
        imp_res = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["drv_cv_public_01"], "share_to_cws": True, "run_cloud_vision": True},
            headers=editor_headers,
        )
        assert imp_res.status_code == 200
        assert imp_res.json()["imported_count"] == 1
        media_id = imp_res.json()["imported_items"][0]["id"]

        # Background task completes inside TestClient context
        row = db_session.query(Media).filter(Media.id == media_id).first()
        db_session.refresh(row)
        assert row.ai_analysis_status == "completed"
        assert row.ai_model == "google-cloud-vision-v1"
        assert row.species_common is None
        assert any(t.tag_name == "Bird" and t.verification_status == "pending" for t in row.tags)

        # Private Drive file cannot be bypassed without OAuth -> returns 403 & records failure
        priv_id = _create_media(client, editor_headers, "drv_cv_private_02")
        priv_res = client.post(
            f"/api/ai/cloud-vision/analyze/{priv_id}",
            headers=editor_headers,
        )
        assert priv_res.status_code == 403
        assert priv_res.json()["error_code"] == "DRIVE_PERMISSION_DENIED"


def test_cloud_vision_repeat_skip_without_drive_download_and_atomic_budget(
    client, editor_headers, viewer_headers, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyTestDriveKey1234567890")
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 2)

    png_bytes = _make_png_bytes()
    media_id = _create_media(client, editor_headers, "cv_repeat_skip_01")
    media_id_2 = _create_media(client, editor_headers, "cv_repeat_skip_02")

    cv_calls = {"n": 0}
    cv_payload = {
        "responses": [
            {
                "labelAnnotations": [{"description": "Forest", "score": 0.92, "topicality": 0.92}],
                "localizedObjectAnnotations": [],
            }
        ]
    }

    class FakeResp:
        status_code = 200
        text = json.dumps(cv_payload)

        def json(self):
            return cv_payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            cv_calls["n"] += 1
            return FakeResp()

    mock_drive_service = MagicMock()
    mock_drive_service.files().get().execute.return_value = {
        "id": "cv_repeat_skip_01",
        "name": "forest.png",
        "mimeType": "image/png",
        "size": str(len(png_bytes)),
    }
    mock_drive_service.files().get_media().execute.return_value = png_bytes

    with patch("googleapiclient.discovery.build", return_value=mock_drive_service), \
         patch("app.services.ai.vision_service.httpx.Client", FakeClient):
        # 1st call uses 2 units (labels + objects) -> reaches 2/2 limit
        r1 = client.post(f"/api/ai/cloud-vision/analyze/{media_id}", headers=editor_headers)
        assert r1.status_code == 200
        assert cv_calls["n"] == 1

        # Repeat call on same Drive-backed media without force=true skips BOTH Drive download and Vision call
        mock_drive_service.files().get_media.reset_mock()
        r_repeat = client.post(f"/api/ai/cloud-vision/analyze/{media_id}", headers=editor_headers)
        assert r_repeat.status_code == 200
        assert cv_calls["n"] == 1
        assert mock_drive_service.files().get_media.call_count == 0

        # Second distinct image exceeds 2-unit cap -> blocked with 429
        r2 = client.post(f"/api/ai/cloud-vision/analyze/{media_id_2}", headers=editor_headers)
        assert r2.status_code == 429
        assert r2.json()["error_code"] == "CLOUD_VISION_MONTHLY_LIMIT_REACHED"
        assert cv_calls["n"] == 1


def test_public_folder_background_indexing_and_job_tracking(
    client, editor_headers, viewer_headers, db_session, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyTestDriveKey1234567890")
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)

    png_bytes = _make_png_bytes()
    mock_drive_service = MagicMock()

    def _get_side_effect(*args, **kwargs):
        fid = kwargs.get("fileId")
        m = MagicMock()
        if fid == "1PublicWildlifeFolder":
            m.execute.return_value = {
                "id": "1PublicWildlifeFolder",
                "name": "CWS Public Samples",
                "mimeType": "application/vnd.google-apps.folder",
            }
        elif fid in ("pub_idx_01", "pub_idx_02"):
            m.execute.return_value = {
                "id": fid,
                "name": f"{fid}.png",
                "mimeType": "image/png",
                "size": str(len(png_bytes)),
            }
        else:
            resp = httplib2.Response({"status": "403"})
            body = b'{"error": {"code": 403, "message": "Forbidden", "errors": [{"reason": "insufficientFilePermissions"}]}}'
            m.execute.side_effect = HttpError(resp=resp, content=body)
        return m

    mock_drive_service.files().get.side_effect = _get_side_effect
    mock_drive_service.files().list().execute.side_effect = [
        {
            "nextPageToken": "page-2",
            "files": [
                {"id": "pub_idx_01", "name": "pub_idx_01.png", "mimeType": "image/png", "size": str(len(png_bytes))}
            ],
        },
        {
            "files": [
                {"id": "pub_idx_02", "name": "pub_idx_02.png", "mimeType": "image/png", "size": str(len(png_bytes))},
                {"id": "pub_idx_01", "name": "pub_idx_01.png", "mimeType": "image/png", "size": str(len(png_bytes))},
            ],
        },
    ]
    mock_drive_service.files().get_media().execute.return_value = png_bytes

    cv_payload = {
        "responses": [
            {
                "labelAnnotations": [{"description": "Wildlife", "score": 0.91, "topicality": 0.91}],
                "localizedObjectAnnotations": [],
            }
        ]
    }

    class FakeCVResp:
        status_code = 200
        text = json.dumps(cv_payload)

        def json(self):
            return cv_payload

    class FakeCVClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            return FakeCVResp()

    with patch("googleapiclient.discovery.build", return_value=mock_drive_service), \
         patch("app.services.ai.vision_service.httpx.Client", FakeCVClient):
        # Private folder rejected synchronously before queuing
        priv_resp = client.post("/api/drive/public/folders/1PrivateFolder/index", headers=editor_headers)
        assert priv_resp.status_code == 403

        # Public folder background indexing succeeds and tracks SyncLog
        idx_resp = client.post(
            "/api/drive/public/folders/1PublicWildlifeFolder/index",
            json={"share_to_cws": True, "run_cloud_vision": True},
            headers=editor_headers,
        )
        assert idx_resp.status_code == 200
        job_data = idx_resp.json()
        assert job_data["durable"] is False
        assert job_data["execution_mode"] == "in_process_background_task"

        job_status = client.get(f"/api/drive/public/sync-jobs/{job_data['job_id']}", headers=viewer_headers)
        assert job_status.status_code == 200
        st = job_status.json()
        assert st["status"] == "success"
        assert st["files_scanned"] == 3
        assert st["files_added"] == 2
        assert st["files_skipped"] == 1


def test_cloud_vision_403_reason_diagnostics_and_budget_release(
    client, editor_headers, viewer_headers, monkeypatch
):
    """
    Verifies two fixes from production Cloud Vision 403 troubleshooting:
    1. Extracts exact Google error details reason tags (e.g. BILLING_DISABLED) into safe diagnostics.
    2. Releases reserved monthly free-tier units when Google rejects a request (400/401/403/5xx).
    """
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLE_LABELS", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLE_OBJECTS", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "AI_PROVIDER", "cloud_vision")

    before_status = client.get("/api/ai/cloud-vision/status", headers=viewer_headers)
    assert before_status.status_code == 200
    baseline_units = before_status.json()["monthly_feature_units_used"]

    media_id = _create_media(client, editor_headers, "cv-403-billing-01")
    png_bytes = _make_png_bytes()

    err_payload = {
        "error": {
            "code": 403,
            "message": "This API method requires billing to be enabled.",
            "status": "PERMISSION_DENIED",
            "details": [
                {
                    "@type": "type.googleapis.com/google.rpc.ErrorInfo",
                    "reason": "BILLING_DISABLED",
                    "domain": "googleapis.com",
                }
            ],
        }
    }

    class ForbiddenResp:
        status_code = 403
        text = json.dumps(err_payload)

        def json(self):
            return err_payload

    class ForbiddenClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            return ForbiddenResp()

    with patch("app.services.ai.vision_service.httpx.Client", ForbiddenClient):
        res = client.post(
            f"/api/ai/cloud-vision/analyze/{media_id}",
            files={"file": ("IMG_015.webp", png_bytes, "image/png")},
            headers=editor_headers,
        )
        assert res.status_code == 403
        body = res.json()
        assert body["error_code"] == "AI_PROVIDER_ERROR"
        assert "BILLING_DISABLED" in body["message"]
        assert "billing" in body["message"].lower()
        assert "AIzaSy" not in body["message"]

    # Media item records failed status and diagnostic message
    media_check = client.get(f"/api/media/{media_id}", headers=viewer_headers)
    assert media_check.status_code == 200
    assert media_check.json()["ai_analysis_status"] == "failed"
    assert "BILLING_DISABLED" in media_check.json()["ai_error_message"]

    # Monthly Cloud Vision units must NOT be charged for rejected requests
    after_status = client.get("/api/ai/cloud-vision/status", headers=viewer_headers)
    assert after_status.status_code == 200
    assert after_status.json()["monthly_feature_units_used"] == baseline_units


def test_unified_analyze_falls_back_to_gemini_on_cloud_vision_403(
    client, editor_headers, viewer_headers, monkeypatch
):
    """
    Verifies POST /api/ai/analyze/{media_id} seamlessly falls back to Gemini when
    Cloud Vision rejects the request (HTTP 403) and GEMINI_API_KEY is configured,
    without consuming Cloud Vision monthly quota units.
    """
    monkeypatch.setattr(settings, "GOOGLE_CLOUD_VISION_API_KEY", "AIzaSyTestCloudVisionKey123456")
    monkeypatch.setattr(settings, "CLOUD_VISION_ENABLED", True)
    monkeypatch.setattr(settings, "CLOUD_VISION_MONTHLY_REQUEST_LIMIT", 900)
    monkeypatch.setattr(settings, "AI_PROVIDER", "cloud_vision")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-fallback-key")
    monkeypatch.setattr(settings, "AI_MODEL", "gemini-2.5-flash")

    status_res = client.get("/api/ai/cloud-vision/status", headers=viewer_headers)
    assert status_res.status_code == 200
    st = status_res.json()
    assert st["ai_provider"] == "cloud_vision"
    assert st["ai_model"] == "gemini-2.5-flash"
    assert st["gemini_configured"] is True
    baseline_units = st["monthly_feature_units_used"]

    media_id = _create_media(client, editor_headers, "cv-fallback-gemini-01")
    png_bytes = _make_png_bytes()

    vision_err_payload = {
        "error": {
            "code": 403,
            "message": "Permission denied on the service.",
            "details": [{"reason": "SERVICE_DISABLED"}],
        }
    }
    gemini_ok_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "description": "Asian elephant moving through Western Ghats forest edge.",
                                    "uncertain": False,
                                    "uncertainty_reason": None,
                                    "categories": [
                                        {"name": "Nature & Wildlife", "confidence": 0.95},
                                        {"name": "Research Friendly", "confidence": 0.91},
                                    ],
                                    "wildlife_metadata": {
                                        "species_common": "Asian Elephant",
                                        "species_scientific": "Elephas maximus",
                                        "habitat": "Tropical moist deciduous forest",
                                    },
                                    "objects_and_scenes": [
                                        {"name": "Asian Elephant", "confidence": 0.94},
                                        {"name": "Forest", "confidence": 0.89},
                                    ],
                                    "keywords": ["Asian Elephant", "Forest"],
                                    "image_quality": {
                                        "quality": "high",
                                        "composition": "centered subject",
                                        "clarity_score": 0.9,
                                    },
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }

    calls = {"vision": 0, "gemini": 0}

    class MixedResp:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    class MixedClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            if "vision.googleapis.com" in url:
                calls["vision"] += 1
                return MixedResp(403, vision_err_payload)
            if "generativelanguage.googleapis.com" in url:
                calls["gemini"] += 1
                return MixedResp(200, gemini_ok_payload)
            raise AssertionError(f"Unexpected URL called: {url}")

    with patch("app.services.ai.vision_service.httpx.Client", MixedClient):
        res = client.post(
            f"/api/ai/analyze/{media_id}",
            files={"file": ("elephant_field.png", png_bytes, "image/png")},
            headers=editor_headers,
        )
        assert res.status_code == 200
        body = res.json()
        assert body["ai_analysis_status"] == "completed"
        assert body["ai_model"] == "gemini-2.5-flash"
        assert body["species_common"] is None
        assert body["ai_wildlife_metadata"]["wildlife_metadata"]["species_common"] == "Asian Elephant"
        assert "Asian Elephant" in body["ai_suggested_tags"]

    assert calls["vision"] == 1
    assert calls["gemini"] == 1

    after_status = client.get("/api/ai/cloud-vision/status", headers=viewer_headers)
    assert after_status.status_code == 200
    assert after_status.json()["monthly_feature_units_used"] == baseline_units

