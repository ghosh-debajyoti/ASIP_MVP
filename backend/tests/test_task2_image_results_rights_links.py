from datetime import datetime, timezone

from app.models.media import Media


def _seed_media_row(
    db_session,
    *,
    media_id: str,
    drive_file_id: str,
    drive_url: str,
    file_name: str,
    usage_rights_status: str = "unknown",
    rights_verified_by: str | None = None,
    rights_verified_at: datetime | None = None,
    review_status: str = "pending",
    external_use_status: str = "not_approved",
    is_shared: bool = True,
    owner_user_id: str = "test-usr-editor",
    source_provider: str = "google_drive",
) -> Media:
    row = Media(
        id=media_id,
        drive_file_id=drive_file_id,
        source_provider=source_provider,
        file_name=file_name,
        mime_type="image/jpeg",
        media_type="image",
        drive_url=drive_url,
        thumbnail_url="https://lh3.googleusercontent.com/sample_thumb",
        species_common="Task2TestSpecies",
        location="Karnataka",
        usage_rights_status=usage_rights_status,
        rights_verified_by=rights_verified_by,
        rights_verified_at=rights_verified_at,
        review_status=review_status,
        external_use_status=external_use_status,
        is_shared=is_shared,
        owner_user_id=owner_user_id,
    )
    db_session.add(row)
    db_session.commit()
    return row


def test_task2_all_image_result_endpoints_expose_rights_external_status_and_validated_source(
    client, db_session, admin_headers, viewer_headers
):
    now = datetime.now(timezone.utc)
    _seed_media_row(
        db_session,
        media_id="t2-cleared-approved",
        drive_file_id="1ValidDriveClearedApproved01",
        drive_url="https://drive.google.com/file/d/1ValidDriveClearedApproved01/view?usp=drivesdk",
        file_name="T2_CLEARED_APPROVED.jpg",
        usage_rights_status="cleared",
        rights_verified_by="Dr. V. Menon",
        rights_verified_at=now,
        review_status="verified",
        external_use_status="approved",
    )
    _seed_media_row(
        db_session,
        media_id="t2-cleared-awaiting",
        drive_file_id="1ValidDriveClearedPending02",
        drive_url="https://drive.google.com/file/d/1ValidDriveClearedPending02/view",
        file_name="T2_CLEARED_AWAITING.jpg",
        usage_rights_status="cleared",
        rights_verified_by="Dr. V. Menon",
        rights_verified_at=now,
        review_status="verified",
        external_use_status="not_approved",
    )
    _seed_media_row(
        db_session,
        media_id="t2-restricted",
        drive_file_id="1ValidDriveRestricted03",
        drive_url="https://drive.google.com/file/d/1ValidDriveRestricted03/view",
        file_name="T2_RESTRICTED.jpg",
        usage_rights_status="restricted",
        review_status="verified",
        external_use_status="blocked",
    )
    _seed_media_row(
        db_session,
        media_id="t2-unclear",
        drive_file_id="1ValidDriveUnclear04",
        drive_url="https://drive.google.com/file/d/1ValidDriveUnclear04/view",
        file_name="T2_UNCLEAR.jpg",
        usage_rights_status="unclear",
        external_use_status="blocked",
    )
    _seed_media_row(
        db_session,
        media_id="t2-missing-url-unknown",
        drive_file_id="",
        drive_url="",
        file_name="T2_MISSING_URL.jpg",
        usage_rights_status="",
        source_provider="",
    )
    _seed_media_row(
        db_session,
        media_id="t2-placeholder-invalid-url",
        drive_file_id="invalid",
        drive_url="https://drive.google.com/file/d/invalid/view",
        file_name="T2_INVALID_URL.jpg",
        usage_rights_status="known",
    )

    for endpoint in (
        "/api/media?search=T2_&page_size=20",
        "/api/search?q=T2_&limit=20",
        "/api/dashboard/recent-media?limit=20",
        "/api/ai/reviews?search=T2_&page_size=20",
    ):
        headers = admin_headers if "/ai/reviews" in endpoint else viewer_headers
        res = client.get(endpoint, headers=headers)
        assert res.status_code == 200, (endpoint, res.text)
        payload = res.json()
        items = payload["items"] if isinstance(payload, dict) and "items" in payload else (
            payload["media"] if isinstance(payload, dict) else payload
        )
        by_id = {item["id"]: item for item in items}

        if "t2-cleared-approved" in by_id:
            approved = by_id["t2-cleared-approved"]
            assert approved["usage_rights_status"] == "cleared"
            assert approved["external_use_status"] == "approved"
            assert approved["source_available"] is True
            assert (
                approved["original_url"]
                == "https://drive.google.com/file/d/1ValidDriveClearedApproved01/view?usp=drivesdk"
            )

        if "t2-cleared-awaiting" in by_id:
            awaiting = by_id["t2-cleared-awaiting"]
            assert awaiting["usage_rights_status"] == "cleared"
            assert awaiting["external_use_status"] == "not_approved"
            assert awaiting["source_available"] is True

        if "t2-restricted" in by_id:
            assert by_id["t2-restricted"]["usage_rights_status"] == "restricted"
            assert by_id["t2-restricted"]["external_use_status"] == "blocked"

        if "t2-unclear" in by_id:
            assert by_id["t2-unclear"]["usage_rights_status"] == "unclear"
            assert by_id["t2-unclear"]["external_use_status"] == "blocked"

        missing = by_id["t2-missing-url-unknown"]
        assert missing["usage_rights_status"] == "unknown"
        assert missing["external_use_status"] == "blocked"
        assert missing["source_available"] is False
        assert missing["original_url"] is None

        invalid = by_id["t2-placeholder-invalid-url"]
        assert invalid["usage_rights_status"] == "pending_verification"
        assert invalid["external_use_status"] == "blocked"
        assert invalid["source_available"] is False
        assert invalid["original_url"] is None


def test_task2_unauthorized_users_cannot_access_private_media_or_source_links(
    client, db_session, admin_headers, viewer_headers
):
    private_media = _seed_media_row(
        db_session,
        media_id="t2-private-secret",
        drive_file_id="1PrivateDriveAsset77",
        drive_url="https://drive.google.com/file/d/1PrivateDriveAsset77/view?usp=drivesdk",
        file_name="PRIVATE_UNSHARED_TIGER.jpg",
        usage_rights_status="cleared",
        rights_verified_by="Admin",
        rights_verified_at=datetime.now(timezone.utc),
        review_status="verified",
        external_use_status="approved",
        is_shared=False,
        owner_user_id="test-usr-admin",
    )

    # Viewer cannot retrieve private media via list, search, recent-media, ask, detail, or source
    assert "t2-private-secret" not in [
        m["id"] for m in client.get("/api/media?search=PRIVATE_UNSHARED", headers=viewer_headers).json()["items"]
    ]
    assert "t2-private-secret" not in [
        m["id"] for m in client.get("/api/search?q=PRIVATE_UNSHARED", headers=viewer_headers).json()["media"]
    ]
    assert "t2-private-secret" not in [
        m["id"] for m in client.get("/api/dashboard/recent-media?limit=20", headers=viewer_headers).json()
    ]
    ask_res = client.post(
        "/api/search/ask",
        json={"question": "PRIVATE_UNSHARED_TIGER"},
        headers=viewer_headers,
    )
    assert ask_res.status_code == 200
    assert "t2-private-secret" not in [s["source_id"] for s in ask_res.json()["sources"]]

    detail_forbidden = client.get(f"/api/media/{private_media.id}", headers=viewer_headers)
    assert detail_forbidden.status_code == 403
    assert "PrivateDriveAsset77" not in detail_forbidden.text

    source_forbidden = client.get(f"/api/media/{private_media.id}/source", headers=viewer_headers)
    assert source_forbidden.status_code == 403
    assert "PrivateDriveAsset77" not in source_forbidden.text

    # Owner / admin retains full access
    admin_detail = client.get(f"/api/media/{private_media.id}", headers=admin_headers)
    assert admin_detail.status_code == 200
    assert admin_detail.json()["original_url"] == "https://drive.google.com/file/d/1PrivateDriveAsset77/view?usp=drivesdk"


def test_task2_non_cleared_rights_remain_blocked_from_external_use(
    client, db_session, admin_headers
):
    for rights_status in ("restricted", "unclear", "unknown", "pending_verification"):
        mid = f"t2-block-{rights_status}"
        _seed_media_row(
            db_session,
            media_id=mid,
            drive_file_id=f"1ValidDrive_{rights_status}",
            drive_url=f"https://drive.google.com/file/d/1ValidDrive_{rights_status}/view",
            file_name=f"BLOCK_{rights_status}.jpg",
            usage_rights_status=rights_status,
            review_status="verified",
            external_use_status="not_approved",
        )
        decision = client.post(
            f"/api/media/{mid}/external-use",
            json={"approved": True, "reason": "Attempt external publication"},
            headers=admin_headers,
        )
        assert decision.status_code == 422

        export_res = client.get(f"/api/media/{mid}/external-export", headers=admin_headers)
        assert export_res.status_code == 422


def test_media_content_proxy_heals_expired_drive_thumbnails_enforces_auth_cors_and_mime(
    client, db_session, viewer_headers, admin_headers, monkeypatch
):
    """
    Verifies GET /api/media/{id}/content:
    - Enforces Firebase authentication (401 unauthenticated) and per-user isolation (403 private non-owner).
    - Resolves live Drive thumbnails / bytes via Drive adapter when stored `lh3.googleusercontent.com` links expire.
    - Returns accurate Content-Type (e.g. image/webp, image/jpeg), Cache-Control, and CORS headers.
    """
    from app.models.drive_connection import DriveConnection
    from app.services.drive.multiuser_drive_service import MultiUserDriveService

    expired_conn = DriveConnection(
        id="conn-expired-preview-test",
        app_user_id="test-usr-admin",
        google_user_id="g-user-01",
        google_email="debajyoti0607@gmail.com",
        connection_status="expired",
        is_cws_shared=True,
    )
    db_session.add(expired_conn)

    drive_public_fallback = Media(
        id="med-preview-expired-thumb",
        drive_file_id="1ExpiredThumbPublicDrive99",
        source_provider="google_drive",
        file_name="IMG_015.webp",
        mime_type="image/webp",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1ExpiredThumbPublicDrive99/view",
        thumbnail_url="https://lh3.googleusercontent.com/drive-storage/EXPIRED_TOKEN_URL=s220",
        preview_url="https://lh3.googleusercontent.com/drive-storage/EXPIRED_TOKEN_URL=s220",
        drive_connection_id="conn-expired-preview-test",
        owner_user_id="test-usr-admin",
        is_shared=True,
        usage_rights_status="unknown",
        review_status="pending",
    )
    private_drive = Media(
        id="med-preview-private",
        drive_file_id="1PrivateOnlyDriveFile88",
        source_provider="google_drive",
        file_name="PRIVATE_ONLY.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1PrivateOnlyDriveFile88/view",
        thumbnail_url="https://lh3.googleusercontent.com/drive-storage/EXPIRED_PRIVATE=s220",
        owner_user_id="test-usr-admin",
        is_shared=False,
        usage_rights_status="unknown",
        review_status="pending",
    )
    db_session.add_all([drive_public_fallback, private_drive])
    db_session.commit()

    # 1. Authentication & access isolation checks
    assert client.get(f"/api/media/{drive_public_fallback.id}/content").status_code == 401
    assert client.get(f"/api/media/{private_drive.id}/content", headers=viewer_headers).status_code == 403

    # 2. Item detail exposes authenticated endpoints cleanly
    detail = client.get(f"/api/media/{drive_public_fallback.id}", headers=viewer_headers).json()
    assert detail["thumbnail_endpoint"] == f"/api/media/{drive_public_fallback.id}/content?variant=thumbnail"
    assert detail["preview_endpoint"] == f"/api/media/{drive_public_fallback.id}/content?variant=preview"

    # 3. Mock Drive adapter returning raw image bytes cleanly (no live network in unit test)
    class _StubDriveAdapter:
        service = None

        def get_file_metadata(self, fid, raise_on_error=False):
            return {
                "id": fid,
                "name": "IMG_015.webp",
                "mimeType": "image/webp",
                "trashed": False,
                "thumbnailLink": None,
            }

        def download_file_bytes(self, fid):
            return {
                "bytes": b"RIFFxxxxWEBPVP8 ",
                "mime_type": "image/webp",
                "file_name": "IMG_015.webp",
                "size": 16,
            }

    monkeypatch.setattr(MultiUserDriveService, "is_api_key_configured", staticmethod(lambda: True))
    monkeypatch.setattr(MultiUserDriveService, "get_api_key_adapter", classmethod(lambda cls: _StubDriveAdapter()))

    # Verify CORS preflight + GET headers cleanly with configured allowed origin
    allowed_origin = "http://localhost:3000"
    preflight = client.options(
        f"/api/media/{drive_public_fallback.id}/content?variant=thumbnail",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == allowed_origin

    res = client.get(
        f"/api/media/{drive_public_fallback.id}/content?variant=thumbnail",
        headers={**viewer_headers, "Origin": allowed_origin},
    )
    assert res.status_code == 200, res.text
    assert res.content == b"RIFFxxxxWEBPVP8 "
    assert res.headers["content-type"].startswith("image/webp")
    assert res.headers["cache-control"] == "private, max-age=1800"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers.get("access-control-allow-origin") == allowed_origin

    # 4. Private file with expired OAuth & unavailable public Drive raises 401 DRIVE_TOKEN_EXPIRED cleanly
    monkeypatch.setattr(MultiUserDriveService, "is_api_key_configured", staticmethod(lambda: False))
    private_conn_res = client.get(
        f"/api/media/{private_drive.id}/content",
        headers=admin_headers,
    )
    # Falls back or reports 401/404 cleanly without returning fake placeholder bytes
    assert private_conn_res.status_code in (401, 404)
    assert b"images.unsplash.com" not in private_conn_res.content
