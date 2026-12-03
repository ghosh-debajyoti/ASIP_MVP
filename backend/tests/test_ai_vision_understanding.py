import json
import struct
import zlib
import httpx
from unittest.mock import patch

from app.core.config import settings


def _make_valid_png_bytes(width: int = 8, height: int = 8, varied: bool = True) -> bytes:
    """Generates minimal valid PNG image bytes locally without external assets."""
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # filter type 0
        for x in range(width):
            if varied:
                raw_rows.extend([(x * 31 + y * 17) % 256, (x * 13 + y * 53) % 256, (x * 7 + y * 29) % 256])
            else:
                raw_rows.extend([128, 128, 128])

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows))
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def _create_test_media(client, editor_headers, drive_id: str, file_name: str = "IMG_0001.png") -> str:
    res = client.post(
        "/api/media",
        json={
            "drive_file_id": drive_id,
            "file_name": file_name,
            "mime_type": "image/png",
            "media_type": "image",
            "drive_url": f"https://drive.google.com/file/d/{drive_id}/view",
            "thumbnail_url": f"https://example.invalid/thumb/{drive_id}.png",
        },
        headers=editor_headers,
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_real_vision_provider_fails_loudly_without_api_key(client, editor_headers):
    """When real AI mode is configured without GEMINI_API_KEY, it must NOT silently fall back to mock."""
    media_id = _create_test_media(client, editor_headers, "drv-no-key-01")
    png_bytes = _make_valid_png_bytes()

    orig_provider = settings.AI_PROVIDER
    orig_key = settings.GEMINI_API_KEY
    settings.AI_PROVIDER = "gemini"
    settings.GEMINI_API_KEY = ""
    try:
        res = client.post(
            f"/api/ai/tag/{media_id}",
            files={"file": ("field_photo.png", png_bytes, "image/png")},
            headers=editor_headers,
        )
        assert res.status_code == 503
        assert res.json()["error_code"] == "AI_PROVIDER_CONFIGURATION_ERROR"
    finally:
        settings.AI_PROVIDER = orig_provider
        settings.GEMINI_API_KEY = orig_key


def test_real_vision_provider_structured_analysis_with_image_bytes(client, editor_headers, reviewer_headers):
    """Tests real VisionAPIService parsing actual image bytes into structured categories, wildlife metadata, and pending tags."""
    media_id = _create_test_media(client, editor_headers, "drv-real-vision-01", file_name="GENERIC_CAM_091.png")
    png_bytes = _make_valid_png_bytes(varied=True)

    gemini_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps({
                                "description": "Adult Bengal tiger walking along a forest trail at dusk.",
                                "uncertain": False,
                                "uncertainty_reason": None,
                                "categories": [
                                    {"name": "Nature & Wildlife", "confidence": 0.97},
                                    {"name": "Research Friendly", "confidence": 0.92},
                                    {"name": "Educational", "confidence": 0.85},
                                ],
                                "wildlife_metadata": {
                                    "species_common": "Bengal Tiger",
                                    "species_scientific": "Panthera tigris tigris",
                                    "behaviour": "Walking along forest trail",
                                    "habitat": "Deciduous forest",
                                    "location": None,
                                    "capture_date": None,
                                    "research_context": "Camera trap wildlife monitoring",
                                },
                                "objects_and_scenes": [
                                    {"name": "Tiger", "confidence": 0.98},
                                    {"name": "Forest trail", "confidence": 0.89},
                                ],
                                "visual_characteristics": ["dusk lighting", "camera trap angle"],
                                "keywords": ["tiger", "camera trap", "forest"],
                                "image_quality": {
                                    "quality": "high",
                                    "composition": "centered subject",
                                    "clarity_score": 0.91,
                                },
                            })
                        }
                    ]
                }
            }
        ]
    }

    call_count = {"n": 0}

    class FakeResponse:
        status_code = 200
        text = json.dumps(gemini_payload)

        def json(self):
            return gemini_payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            call_count["n"] += 1
            return FakeResponse()

    orig_provider = settings.AI_PROVIDER
    orig_key = settings.GEMINI_API_KEY
    settings.AI_PROVIDER = "gemini"
    settings.GEMINI_API_KEY = "test-gemini-key"
    try:
        with patch("app.services.ai.vision_service.httpx.Client", FakeClient):
            # 1. Add a manual verified tag BEFORE AI analysis to verify it is preserved
            manual_res = client.post(
                f"/api/ai/reviews/{media_id}/tags/manual",
                json={"tag_name": "Nagarhole Grid A4"},
                headers=editor_headers,
            )
            assert manual_res.status_code == 200

            # 2. Run AI analysis with real image bytes
            res = client.post(
                f"/api/ai/tag/{media_id}",
                files={"file": ("GENERIC_CAM_091.png", png_bytes, "image/png")},
                headers=editor_headers,
            )
            assert res.status_code == 200
            data = res.json()

            assert data["ai_analysis_status"] == "completed"
            assert data["ai_model"] == settings.AI_MODEL
            assert isinstance(data["ai_processing_ms"], int)
            assert data["ai_analyzed_at"] is not None
            assert len(data["ai_categories"]) == 3
            assert {c["name"] for c in data["ai_categories"]} == {
                "Nature & Wildlife",
                "Research Friendly",
                "Educational",
            }
            assert data["ai_wildlife_metadata"]["wildlife_metadata"]["species_scientific"] == "Panthera tigris tigris"
            assert data["ai_wildlife_metadata"]["image_quality"]["clarity_score"] == 0.91

            # Manual verified tag is preserved and verified; AI tags remain pending ('suggested')
            assert "Nagarhole Grid A4" in data["verified_tags"]
            ai_tags = [t for t in data["detailed_tags"] if t["source"] == "ai"]
            assert len(ai_tags) > 0
            assert all(t["status"] == "suggested" for t in ai_tags)

            # 3. Duplicate unchanged image bytes must NOT re-call the AI provider
            res_cached = client.post(
                f"/api/ai/tag/{media_id}",
                files={"file": ("GENERIC_CAM_091.png", png_bytes, "image/png")},
                headers=editor_headers,
            )
            assert res_cached.status_code == 200
            assert call_count["n"] == 1

            # 4. Human reviewer approves one tag and rejects another
            first_ai = ai_tags[0]
            second_ai = ai_tags[1]
            app_res = client.post(
                f"/api/ai/reviews/{media_id}/tags/{first_ai['id']}/approve",
                headers=reviewer_headers,
            )
            assert app_res.status_code == 200
            app_tag = next(t for t in app_res.json()["detailed_tags"] if t["id"] == first_ai["id"])
            assert app_tag["status"] == "approved"
            assert app_tag["reviewedBy"] == "Dr. V. Menon"
            assert app_tag["reviewedAt"] is not None

            rej_res = client.post(
                f"/api/ai/reviews/{media_id}/tags/{second_ai['id']}/reject",
                headers=reviewer_headers,
            )
            assert rej_res.status_code == 200
            rej_tag = next(t for t in rej_res.json()["detailed_tags"] if t["id"] == second_ai["id"])
            assert rej_tag["status"] == "rejected"

            # 5. Re-running with force=true still preserves manual & human-approved tags
            res_forced = client.post(
                f"/api/ai/tag/{media_id}?force=true",
                files={"file": ("GENERIC_CAM_091.png", png_bytes, "image/png")},
                headers=editor_headers,
            )
            assert res_forced.status_code == 200
            assert call_count["n"] == 2
            assert "Nagarhole Grid A4" in res_forced.json()["verified_tags"]
            assert first_ai["name"] in res_forced.json()["verified_tags"]
    finally:
        settings.AI_PROVIDER = orig_provider
        settings.GEMINI_API_KEY = orig_key


def test_uncertain_image_classification_and_provider_error_handling(client, editor_headers):
    """Tests uncertain byte classification in mock mode and rate-limit error tracking in real mode."""
    # 1. Mock mode with uniform/blank bytes marks uncertain=True
    media_id = _create_test_media(client, editor_headers, "drv-uncertain-01")
    blank_bytes = b"\x00" * 32  # insufficient / uniform bytes

    orig_provider = settings.AI_PROVIDER
    settings.AI_PROVIDER = "mock"
    res_uncertain = client.post(
        f"/api/ai/tag/{media_id}",
        files={"file": ("blank.png", blank_bytes, "image/png")},
        headers=editor_headers,
    )
    assert res_uncertain.status_code == 200
    assert res_uncertain.json()["ai_analysis_status"] == "uncertain"
    assert res_uncertain.json()["ai_wildlife_metadata"]["uncertain"] is True

    # 2. Real mode rate-limit (429) retries and records failed status cleanly
    class RateLimitResponse:
        status_code = 429
        text = "Rate limit exceeded"

    class RateLimitClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            return RateLimitResponse()

    orig_key = settings.GEMINI_API_KEY
    orig_retries = settings.AI_MAX_RETRIES
    orig_backoff = settings.AI_RETRY_BACKOFF_SECONDS
    settings.AI_PROVIDER = "gemini"
    settings.GEMINI_API_KEY = "test-gemini-key"
    settings.AI_MAX_RETRIES = 1
    settings.AI_RETRY_BACKOFF_SECONDS = 0.0
    try:
        with patch("app.services.ai.vision_service.httpx.Client", RateLimitClient):
            err_res = client.post(
                f"/api/ai/tag/{media_id}?force=true",
                files={"file": ("photo.png", _make_valid_png_bytes(), "image/png")},
                headers=editor_headers,
            )
            assert err_res.status_code == 429
            assert err_res.json()["error_code"] == "AI_PROVIDER_ERROR"

        # Media record reflects failed status and error message
        media_check = client.get(f"/api/media/{media_id}", headers=editor_headers)
        assert media_check.status_code == 200
        assert media_check.json()["ai_analysis_status"] == "failed"
        assert "429" in media_check.json()["ai_error_message"]
    finally:
        settings.AI_PROVIDER = orig_provider
        settings.GEMINI_API_KEY = orig_key
        settings.AI_MAX_RETRIES = orig_retries
        settings.AI_RETRY_BACKOFF_SECONDS = orig_backoff


def test_unified_analyze_fetches_oauth_drive_bytes_with_gemini(
    client, admin_headers, db_session, monkeypatch
):
    """
    Verifies POST /api/ai/analyze/{media_id} fetches image bytes from the user's
    connected OAuth Google Drive when running with AI_PROVIDER='gemini' (without file upload).
    """
    from datetime import datetime, timedelta, timezone
    from unittest.mock import MagicMock

    from app.core.encryption import encrypt_token
    from app.models.drive_connection import DriveConnection

    now = datetime.now(timezone.utc)
    conn = DriveConnection(
        app_user_id="test-usr-admin",
        google_user_id="g-oauth-gemini-user",
        google_email="gemini.oauth@cwsindia.org",
        encrypted_access_token=encrypt_token("ya29.oauth-gemini-access"),
        encrypted_refresh_token=encrypt_token("1//oauth-gemini-refresh"),
        token_expiry=now + timedelta(hours=1),
        connection_status="active",
        connected_at=now,
    )
    db_session.add(conn)
    db_session.commit()

    media_id = _create_test_media(
        client,
        admin_headers,
        drive_id="oauth-gemini-img-01",
        file_name="IMG_015.png",
    )
    png_bytes = _make_valid_png_bytes()

    mock_drive_service = MagicMock()
    mock_drive_service.files().get().execute.return_value = {
        "id": "oauth-gemini-img-01",
        "name": "IMG_015.png",
        "mimeType": "image/png",
        "size": str(len(png_bytes)),
    }
    mock_drive_service.files().get_media().execute.return_value = png_bytes

    gemini_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "description": "Bengal tiger drinking near woodland waterhole.",
                                    "uncertain": False,
                                    "uncertainty_reason": None,
                                    "categories": [
                                        {"name": "Nature & Wildlife", "confidence": 0.97},
                                    ],
                                    "wildlife_metadata": {
                                        "species_common": "Bengal Tiger",
                                        "species_scientific": "Panthera tigris",
                                        "habitat": "Dry deciduous forest",
                                    },
                                    "objects_and_scenes": [
                                        {"name": "Bengal Tiger", "confidence": 0.96},
                                    ],
                                    "keywords": ["Bengal Tiger", "Forest"],
                                    "image_quality": {
                                        "quality": "high",
                                        "composition": "centered subject",
                                        "clarity_score": 0.92,
                                    },
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }

    class GeminiResp:
        status_code = 200
        text = json.dumps(gemini_payload)

        def json(self):
            return gemini_payload

    class GeminiClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            assert "generativelanguage.googleapis.com" in url
            return GeminiResp()

    monkeypatch.setattr(settings, "AI_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-gemini-oauth-key")
    monkeypatch.setattr(settings, "AI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-oauth-client-id")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "test-oauth-client-secret")

    with patch("googleapiclient.discovery.build", return_value=mock_drive_service), patch(
        "app.services.ai.vision_service.httpx.Client", GeminiClient
    ):
        res = client.post(
            f"/api/ai/analyze/{media_id}",
            headers=admin_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["ai_analysis_status"] == "completed"
        assert data["ai_model"] == "gemini-2.5-flash"
        assert data["species_common"] is None
        assert data["ai_wildlife_metadata"]["wildlife_metadata"]["species_common"] == "Bengal Tiger"
        assert "Bengal Tiger" in data["ai_suggested_tags"]
