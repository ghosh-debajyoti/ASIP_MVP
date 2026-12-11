import os
import tempfile
from unittest.mock import MagicMock, patch

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.core.config import settings
from app.models.media import Media


def _create_controlled_media(
    client,
    headers,
    drive_id: str,
    *,
    usage_rights_status: str = "unknown",
    usage_license: str | None = None,
    copyright_holder: str | None = None,
    rights_source: str | None = None,
    usage_restrictions: str | None = None,
    is_shared: bool = True,
) -> dict:
    payload = {
        "drive_file_id": drive_id,
        "file_name": f"{drive_id}.jpg",
        "mime_type": "image/jpeg",
        "media_type": "image",
        "drive_url": f"https://drive.google.com/file/d/{drive_id}/view",
        "thumbnail_url": "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80",
        "usage_rights_status": usage_rights_status,
        "is_shared": is_shared,
    }
    if usage_license is not None:
        payload["usage_license"] = usage_license
    if copyright_holder is not None:
        payload["copyright_holder"] = copyright_holder
    if rights_source is not None:
        payload["rights_source"] = rights_source
    if usage_restrictions is not None:
        payload["usage_restrictions"] = usage_restrictions

    res = client.post("/api/media", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def test_phase2_missing_rights_defaults_to_unknown_and_blocks_external_use(
    client, editor_headers, reviewer_headers, viewer_headers, monkeypatch
):
    """
    Test 1 — Missing Rights Information:
    - Newly created or Drive-imported media with missing rights defaults to 'unknown'.
    - Internal archive read access remains allowed for authorized staff,
      while external-use approval & export are strictly blocked (HTTP 422).
    """
    # 1. Direct media creation without specifying usage_rights_status
    res = client.post(
        "/api/media",
        json={
            "drive_file_id": "p2_missing_01",
            "file_name": "P2_MISSING_RIGHTS.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/p2_missing_01/view",
            "thumbnail_url": "https://lh3.googleusercontent.com/p2_missing_01",
        },
        headers=editor_headers,
    )
    assert res.status_code == 201
    created = res.json()
    media_id = created["id"]
    assert created["usage_rights_status"] == "unknown"
    assert created["rights_verified"] is False
    assert created["external_use_eligible"] is False
    assert created["external_use_status"] == "blocked"

    # Internal access for authorized viewer still works
    internal_view = client.get(f"/api/media/{media_id}", headers=viewer_headers)
    assert internal_view.status_code == 200

    # External-use approval & export blocked
    ext_try = client.post(
        f"/api/media/{media_id}/external-use",
        json={"approved": True},
        headers=reviewer_headers,
    )
    assert ext_try.status_code == 422
    assert ext_try.json()["error_code"] == "EXTERNAL_USE_BLOCKED"

    export_try = client.get(f"/api/media/{media_id}/external-export", headers=viewer_headers)
    assert export_try.status_code == 422
    assert export_try.json()["error_code"] == "EXTERNAL_USE_BLOCKED"

    # 2. Simulated/public Drive import also starts as 'unknown', never 'cleared'
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidPhase2Key1234567890")
    mock_service = MagicMock()
    mock_service.files().get().execute.return_value = {
        "id": "1PublicDriveRightsTest01",
        "name": "PUBLIC_DRIVE_SAMPLE.jpg",
        "mimeType": "image/jpeg",
        "size": "102400",
        "webViewLink": "https://drive.google.com/file/d/1PublicDriveRightsTest01/view",
        "trashed": False,
    }
    with patch("googleapiclient.discovery.build", return_value=mock_service):
        imp = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["1PublicDriveRightsTest01"], "share_to_cws": True},
            headers=editor_headers,
        )
        assert imp.status_code == 200
        imp_id = imp.json()["imported_items"][0]["id"]
    imp_detail = client.get(f"/api/media/{imp_id}", headers=viewer_headers).json()
    assert imp_detail["usage_rights_status"] == "unknown"
    assert imp_detail["external_use_status"] == "blocked"


def test_phase2_unclear_and_restricted_rights_block_external_use(
    client, editor_headers, reviewer_headers, viewer_headers
):
    """
    Test 2 — Unclear Rights & Test 3 — Restricted Rights:
    - Confirms 'unclear' and 'restricted' states persist accurately and block all external-use actions.
    """
    unclear = _create_controlled_media(
        client,
        editor_headers,
        "p2_unclear_01",
        usage_rights_status="unclear",
        rights_source="Conflicting contributor email thread",
    )
    assert unclear["usage_rights_status"] == "unclear"
    assert unclear["external_use_status"] == "blocked"

    ext_unclear = client.post(
        f"/api/media/{unclear['id']}/external-use",
        json={"approved": True},
        headers=reviewer_headers,
    )
    assert ext_unclear.status_code == 422
    assert "unclear" in ext_unclear.json()["message"].lower()

    restricted = _create_controlled_media(
        client,
        editor_headers,
        "p2_restricted_01",
        usage_rights_status="restricted",
        usage_restrictions="Strictly internal research only; sensitive nesting location.",
    )
    assert restricted["usage_rights_status"] == "restricted"
    assert restricted["external_use_status"] == "blocked"

    ext_restricted = client.post(
        f"/api/media/{restricted['id']}/external-use",
        json={"approved": True},
        headers=reviewer_headers,
    )
    assert ext_restricted.status_code == 422
    assert "restriction" in ext_restricted.json()["message"].lower()

    # Restricted assets also remain blocked from external AI submission
    ai_res = client.post(f"/api/ai/tag/{restricted['id']}", headers=editor_headers)
    assert ai_res.status_code == 422

    # Filtering by usage_rights works cleanly across states
    list_unclear = client.get("/api/media?usage_rights=unclear", headers=viewer_headers)
    assert list_unclear.status_code == 200
    assert any(m["id"] == unclear["id"] for m in list_unclear.json()["items"])


def test_phase2_pending_verification_and_cleared_provenance_workflow(
    client, editor_headers, reviewer_headers, viewer_headers
):
    """
    Test 4 — Pending Verification & Test 5 — Cleared Rights:
    - Supplied unverified rights enter 'pending_verification' and block external use.
    - Clearing requires authorized Reviewer/Admin + provenance (license/consent + holder/source).
    - Clearing rights makes media eligible only after human verification, never auto-approving external use.
    """
    supplied = _create_controlled_media(
        client,
        editor_headers,
        "p2_pending_ver_01",
        usage_rights_status="pending_verification",
        usage_license="CC-BY-NC 4.0",
        copyright_holder="CWS Field Team",
    )
    mid = supplied["id"]
    assert supplied["usage_rights_status"] == "pending_verification"
    assert supplied["rights_verified"] is False
    assert supplied["external_use_status"] == "blocked"

    # External use stays blocked while pending_verification
    blocked_ext = client.post(
        f"/api/media/{mid}/external-use",
        json={"approved": True},
        headers=reviewer_headers,
    )
    assert blocked_ext.status_code == 422

    # Reviewer cannot mark Cleared without rights source or holder when license is absent
    empty_item = _create_controlled_media(client, editor_headers, "p2_empty_clear_01")
    missing_prov = client.post(
        f"/api/media/{empty_item['id']}/rights",
        json={"usage_rights_status": "cleared"},
        headers=reviewer_headers,
    )
    assert missing_prov.status_code == 422
    assert missing_prov.json()["error_code"] == "VALIDATION_ERROR"

    # Reviewer verifies & clears rights with documented license and source
    cleared = client.post(
        f"/api/media/{mid}/rights",
        json={
            "usage_rights_status": "cleared",
            "usage_license": "CC-BY-NC 4.0",
            "copyright_holder": "Centre for Wildlife Studies",
            "credit_requirements": "Credit: Centre for Wildlife Studies",
            "rights_source": "Signed Contributor Agreement #CWS-2026-08",
            "reason": "Verified signed donor agreement.",
        },
        headers=reviewer_headers,
    )
    assert cleared.status_code == 200
    cbody = cleared.json()
    assert cbody["usage_rights_status"] == "cleared"
    assert cbody["rights_verified"] is True
    assert cbody["rights_verified_by"] == "Dr. V. Menon"
    assert cbody["rights_verified_at"] is not None
    # Rights clearance alone must NOT auto-approve external publication (review_status still pending!)
    assert cbody["review_status"] == "pending"
    assert cbody["external_use_eligible"] is False
    assert cbody["external_use_status"] == "blocked"


def test_phase2_human_approval_integration_and_auto_revocation(
    client, editor_headers, reviewer_headers, viewer_headers
):
    """
    Test 6 — Human Approval Integration & Regression Check on AI Review:
    - Cleared image must pass human content/tag verification before external-use approval.
    - AI-generated tags alone never satisfy human approval or clear rights.
    - Downgrading rights away from Cleared automatically revokes prior external-use approval.
    """
    item = _create_controlled_media(
        client,
        editor_headers,
        "p2_human_flow_01",
        usage_rights_status="unknown",
    )
    mid = item["id"]

    # Reviewer clears rights
    clr = client.post(
        f"/api/media/{mid}/rights",
        json={
            "usage_rights_status": "cleared",
            "usage_license": "CC-BY 4.0 CWS",
            "copyright_holder": "CWS Field Archive",
            "rights_source": "Donor Release #2026-12",
        },
        headers=reviewer_headers,
    )
    assert clr.status_code == 200

    # AI tagging runs -> sets AI suggestions pending, NEVER clears or approves external use
    ai_res = client.post(f"/api/ai/tag/{mid}", headers=editor_headers)
    assert ai_res.status_code == 200
    assert ai_res.json()["review_status"] == "pending"
    assert ai_res.json()["external_use_eligible"] is False

    # External-use approval STILL blocked until human reviewer completes content review
    ext_before_review = client.post(
        f"/api/media/{mid}/external-use",
        json={"approved": True},
        headers=reviewer_headers,
    )
    assert ext_before_review.status_code == 422
    assert "human content review" in ext_before_review.json()["message"].lower()

    # Reviewer approves all AI tags -> review_status becomes 'verified'
    app_all = client.post(f"/api/ai/reviews/{mid}/approve-all", headers=reviewer_headers)
    assert app_all.status_code == 200
    assert app_all.json()["review_status"] == "verified"
    assert app_all.json()["external_use_eligible"] is True
    assert app_all.json()["external_use_status"] == "not_approved"

    # Reviewer explicitly approves for external use
    ext_ok = client.post(
        f"/api/media/{mid}/external-use",
        json={"approved": True, "reason": "Cleared and human-verified for annual report."},
        headers=reviewer_headers,
    )
    assert ext_ok.status_code == 200
    assert ext_ok.json()["external_use_status"] == "approved"
    assert ext_ok.json()["external_use_approved_by"] == "Dr. V. Menon"

    # External export now succeeds
    exp = client.get(f"/api/media/{mid}/external-export", headers=viewer_headers)
    assert exp.status_code == 200
    assert exp.json()["usage_rights_status"] == "cleared"
    assert exp.json()["copyright_holder"] == "CWS Field Archive"

    # If rights later become Restricted, external-use approval is automatically revoked
    revoke_via_rights = client.post(
        f"/api/media/{mid}/rights",
        json={
            "usage_rights_status": "restricted",
            "usage_restrictions": "Contributor requested embargo.",
            "reason": "Embargo notice received.",
        },
        headers=reviewer_headers,
    )
    assert revoke_via_rights.status_code == 200
    assert revoke_via_rights.json()["external_use_status"] == "blocked"
    assert revoke_via_rights.json()["external_use_eligible"] is False

    # External export is immediately blocked again
    exp_blocked = client.get(f"/api/media/{mid}/external-export", headers=viewer_headers)
    assert exp_blocked.status_code == 422


def test_phase2_backend_enforcement_and_role_boundaries(
    client, admin_headers, reviewer_headers, editor_headers, viewer_headers
):
    """
    Test 7 — Backend Enforcement & Test 8 — Role and Permission Boundaries:
    - Direct API calls cannot bypass rights clearance or role rules.
    - Viewer & Editor cannot clear rights, lift restrictions, self-verify content,
      or approve external use.
    - /api/auth/me reflects canVerifyRights and canApproveExternalUse accurately.
    """
    assert client.get("/api/auth/me", headers=viewer_headers).json()["permissions"]["canVerifyRights"] is False
    assert client.get("/api/auth/me", headers=editor_headers).json()["permissions"]["canVerifyRights"] is False
    assert client.get("/api/auth/me", headers=reviewer_headers).json()["permissions"]["canVerifyRights"] is True
    assert client.get("/api/auth/me", headers=admin_headers).json()["permissions"]["canApproveExternalUse"] is True

    # Editor cannot create pre-cleared media directly
    editor_preclear = client.post(
        "/api/media",
        json={
            "drive_file_id": "p2_editor_bypass_create",
            "file_name": "BYPASS.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/p2_editor_bypass_create/view",
            "thumbnail_url": "https://images.unsplash.com/photo-1",
            "usage_rights_status": "cleared",
        },
        headers=editor_headers,
    )
    assert editor_preclear.status_code == 403

    item = _create_controlled_media(client, editor_headers, "p2_rbac_target_01", usage_rights_status="unknown")
    mid = item["id"]

    # Viewer forbidden everywhere mutating
    assert client.patch(f"/api/media/{mid}", json={"location": "Test"}, headers=viewer_headers).status_code == 403
    assert client.post(f"/api/media/{mid}/rights", json={"usage_rights_status": "cleared"}, headers=viewer_headers).status_code == 403
    assert client.post(f"/api/media/{mid}/external-use", json={"approved": True}, headers=viewer_headers).status_code == 403

    # Editor forbidden from dedicated /rights verification, /external-use, self-verifying review_status, or setting cleared via PATCH
    assert client.post(
        f"/api/media/{mid}/rights",
        json={"usage_rights_status": "cleared", "usage_license": "CC-BY", "rights_source": "self"},
        headers=editor_headers,
    ).status_code == 403
    assert client.post(f"/api/media/{mid}/external-use", json={"approved": True}, headers=editor_headers).status_code == 403
    assert client.patch(f"/api/media/{mid}", json={"usage_rights_status": "cleared"}, headers=editor_headers).status_code == 403
    assert client.patch(f"/api/media/{mid}", json={"review_status": "verified"}, headers=editor_headers).status_code == 403

    # Once restricted, Editor cannot modify or downgrade protection via PATCH
    restr_item = _create_controlled_media(client, editor_headers, "p2_rbac_restr_02", usage_rights_status="restricted")
    assert client.patch(
        f"/api/media/{restr_item['id']}",
        json={"usage_rights_status": "pending_verification"},
        headers=editor_headers,
    ).status_code == 403

    # Admin can manage rights and external-use just like Reviewer
    admin_clr = client.post(
        f"/api/media/{mid}/rights",
        json={
            "usage_rights_status": "cleared",
            "usage_license": "CC-BY-NC 4.0",
            "rights_source": "Institutional Archive Release",
            "copyright_holder": "CWS",
        },
        headers=admin_headers,
    )
    assert admin_clr.status_code == 200
    assert admin_clr.json()["usage_rights_status"] == "cleared"


def test_phase2_existing_media_records_and_alembic_006_preservation(
    client, viewer_headers, db_session
):
    """
    Test 9 — Existing Media Records:
    - Pre-existing records with 'unknown', 'restricted', or legacy 'known' remain intact.
    - Legacy unverified 'known' NEVER silently becomes Cleared in migrations or policy checks.
    """
    # 1. Verify legacy unverified 'known' ORM record maps safely to pending_verification & blocks external use
    legacy_known = Media(
        id="med-legacy-known-unverified",
        drive_file_id="1LegacyKnownFile99",
        file_name="LEGACY_KNOWN.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1LegacyKnownFile99/view",
        thumbnail_url="",
        usage_rights_status="known",
        review_status="verified",
        is_shared=True,
    )
    db_session.add(legacy_known)
    db_session.commit()

    res = client.get("/api/media/med-legacy-known-unverified", headers=viewer_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["usage_rights_status"] == "pending_verification"
    assert body["rights_verified"] is False
    assert body["external_use_eligible"] is False
    assert body["external_use_status"] == "blocked"

    # 2. Verify Alembic 005 -> 006 (head) preserves all existing records & defaults
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_ini = os.path.join(backend_dir, "alembic.ini")
    with tempfile.NamedTemporaryFile(suffix=".db") as tmp_db:
        db_url = f"sqlite:///{tmp_db.name}"
        orig_url = settings.DATABASE_URL
        old_env = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = db_url
        settings.DATABASE_URL = db_url
        try:
            cfg = Config(alembic_ini)
            cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
            command.upgrade(cfg, "005_source_reference_metadata")
            eng = create_engine(db_url)
            with eng.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO media (id, drive_file_id, file_name, mime_type, media_type, drive_url, thumbnail_url, "
                    "keywords, usage_rights_status, review_status, ai_analysis_status, ai_categories, is_shared, "
                    "last_synced_at, created_at, updated_at) "
                    "VALUES ('m-old-unk', '1OldUnk', 'OLD_UNK.jpg', 'image/jpeg', 'image', "
                    "'https://drive.google.com/file/d/1OldUnk/view', '', '[]', 'unknown', 'pending', "
                    "'not_analyzed', '[]', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
                conn.exec_driver_sql(
                    "INSERT INTO media (id, drive_file_id, file_name, mime_type, media_type, drive_url, thumbnail_url, "
                    "keywords, usage_rights_status, review_status, ai_analysis_status, ai_categories, is_shared, "
                    "last_synced_at, created_at, updated_at) "
                    "VALUES ('m-old-known', '1OldKnown', 'OLD_KNOWN.jpg', 'image/jpeg', 'image', "
                    "'https://drive.google.com/file/d/1OldKnown/view', '', '[]', 'known', 'verified', "
                    "'completed', '[]', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )

            command.upgrade(cfg, "head")
            insp = inspect(eng)
            cols = {c["name"] for c in insp.get_columns("media")}
            assert {"copyright_holder", "usage_restrictions", "rights_source", "rights_verified_at", "external_use_status"}.issubset(cols)
            with eng.connect() as conn:
                rows = dict(
                    conn.exec_driver_sql(
                        "SELECT id, usage_rights_status FROM media WHERE id IN ('m-old-unk', 'm-old-known')"
                    ).fetchall()
                )
                assert rows["m-old-unk"] == "unknown"
                assert rows["m-old-known"] == "known"  # Never silently promoted to 'cleared'
        finally:
            settings.DATABASE_URL = orig_url
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)


def test_phase2_audit_trail_and_privacy(
    client, editor_headers, reviewer_headers, admin_headers, viewer_headers, db_session
):
    """
    Test 10 — Audit Trail:
    - Records previous status, new status, user, timestamp, and reason for every rights/external-use change.
    - Respects private media permission boundaries and never leaks admin credentials or secrets.
    """
    item = _create_controlled_media(
        client,
        editor_headers,
        "p2_audit_priv_01",
        usage_rights_status="unknown",
        is_shared=False,  # Private to editor/admin
    )
    mid = item["id"]

    # Transition 1: Editor supplies rights claim -> pending_verification
    res1 = client.patch(
        f"/api/media/{mid}",
        json={
            "usage_rights_status": "pending_verification",
            "usage_license": "CC-BY-NC 4.0",
            "rights_source": "Field team upload log",
            "rights_change_reason": "Submitting initial donor metadata",
        },
        headers=editor_headers,
    )
    assert res1.status_code == 200

    # Transition 2: Admin clears rights
    res2 = client.post(
        f"/api/media/{mid}/rights",
        json={
            "usage_rights_status": "cleared",
            "usage_license": "CC-BY-NC 4.0",
            "copyright_holder": "Centre for Wildlife Studies",
            "rights_source": "Donor Release #99",
            "reason": "Agreement verified by Admin",
        },
        headers=admin_headers,
    )
    assert res2.status_code == 200

    # Verify history on private asset is allowed for Admin/Editor owner, forbidden (403) for Viewer
    assert client.get(f"/api/media/{mid}/rights/history", headers=viewer_headers).status_code == 403

    hist = client.get(f"/api/media/{mid}/rights/history", headers=editor_headers)
    assert hist.status_code == 200
    items = hist.json()["items"]
    assert len(items) >= 2

    latest = items[0]
    assert latest["previous_status"] == "pending_verification"
    assert latest["new_status"] == "cleared"
    assert latest["changed_by"] == "Dr. Krithi K. Karanth"
    assert latest["reason"] == "Agreement verified by Admin"
    assert latest["timestamp"]
    assert "debajyoti0607" not in hist.text
    assert "krithi.test@cwsindia.org" not in hist.text


def test_phase2_background_ai_blocked_and_review_revert_revokes_external_use(
    client, editor_headers, reviewer_headers, db_session
):
    """
    Verifies two hardening guards:
    - Background AI routes reject 'restricted' assets synchronously with HTTP 422.
    - Reverting human review_status to 'pending' automatically revokes external_use_status in DB & audit trail.
    """
    restricted = _create_controlled_media(
        client,
        editor_headers,
        "p2_bg_restr_01",
        usage_rights_status="restricted",
        usage_restrictions="No external AI processing.",
    )
    for ep in (
        f"/api/ai/analyze/{restricted['id']}?background=true",
        f"/api/ai/cloud-vision/analyze/{restricted['id']}?background=true",
    ):
        res = client.post(ep, headers=editor_headers)
        assert res.status_code == 422
        assert "restricted" in res.json()["message"].lower()

    cleared_item = _create_controlled_media(
        client,
        editor_headers,
        "p2_revert_rev_02",
        usage_rights_status="unknown",
    )
    mid = cleared_item["id"]
    assert (
        client.post(
            f"/api/media/{mid}/rights",
            json={
                "usage_rights_status": "cleared",
                "usage_license": "CC-BY 4.0",
                "copyright_holder": "CWS",
                "rights_source": "Donor Release",
            },
            headers=reviewer_headers,
        ).status_code
        == 200
    )
    assert client.patch(f"/api/media/{mid}", json={"review_status": "verified"}, headers=reviewer_headers).status_code == 200
    assert client.post(f"/api/media/{mid}/external-use", json={"approved": True}, headers=reviewer_headers).status_code == 200

    reverted = client.patch(f"/api/media/{mid}", json={"review_status": "pending"}, headers=editor_headers)
    assert reverted.status_code == 200
    assert reverted.json()["external_use_status"] == "blocked"

    row = db_session.query(Media).filter(Media.id == mid).first()
    assert row is not None
    assert row.external_use_status == "not_approved"
    assert row.external_use_approved_by is None

    hist = client.get(f"/api/media/{mid}/rights/history", headers=reviewer_headers).json()["items"]
    assert any(h["action"] == "external_use_revoked" and h["new_status"] == "not_approved" for h in hist)


def test_cross_phase_links_rights_and_safe_neon_upgrade_script(
    client, editor_headers, reviewer_headers, viewer_headers, monkeypatch
):
    """
    Verifies Phase 1 + Phase 2 end-to-end integration and safe upgrade runner:
    - API-key import retains valid original_url & blocks external export until cleared+verified+approved.
    - Verified & externally-approved media without a valid Drive URL still exports safely with original_url=None.
    - verify_and_upgrade_neon refuses backend/cws_archive.db and upgrades pre-005 DB with verified backup & indexes.
    """
    from app.database.migrations import run_schema_migrations
    from scripts.verify_and_upgrade_neon import run_safe_upgrade

    # 1. API-key import -> internal original_url works, external export blocked, then cleared+verified+approved
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidCrossPhaseKey123456")
    mock_service = MagicMock()
    mock_service.files().get().execute.return_value = {
        "id": "1CrossPhaseDriveFile01",
        "name": "CROSS_PHASE_TIGER.jpg",
        "mimeType": "image/jpeg",
        "size": "102400",
        "webViewLink": "https://drive.google.com/file/d/1CrossPhaseDriveFile01/view",
        "parents": ["1CrossPhaseParent01"],
        "trashed": False,
    }
    with patch("googleapiclient.discovery.build", return_value=mock_service):
        imp = client.post(
            "/api/drive/public/import",
            json={"file_ids": ["1CrossPhaseDriveFile01"], "share_to_cws": True},
            headers=editor_headers,
        )
        assert imp.status_code == 200
        mid = imp.json()["imported_items"][0]["id"]

    src_internal = client.get(f"/api/media/{mid}/source", headers=viewer_headers)
    assert src_internal.status_code == 200
    assert src_internal.json()["original_url"] == "https://drive.google.com/file/d/1CrossPhaseDriveFile01/view"
    assert client.get(f"/api/media/{mid}/external-export", headers=viewer_headers).status_code == 422

    assert (
        client.post(
            f"/api/media/{mid}/rights",
            json={
                "usage_rights_status": "cleared",
                "usage_license": "CC-BY 4.0",
                "copyright_holder": "CWS",
                "rights_source": "Public Archive Grant",
            },
            headers=reviewer_headers,
        ).status_code
        == 200
    )
    assert client.patch(f"/api/media/{mid}", json={"review_status": "verified"}, headers=reviewer_headers).status_code == 200
    assert client.post(f"/api/media/{mid}/external-use", json={"approved": True}, headers=reviewer_headers).status_code == 200

    exported = client.get(f"/api/media/{mid}/external-export", headers=viewer_headers)
    assert exported.status_code == 200
    assert exported.json()["drive_file_id"] == "1CrossPhaseDriveFile01"
    assert exported.json()["original_url"] == "https://drive.google.com/file/d/1CrossPhaseDriveFile01/view"

    # 2. Safe cleared/approved export when source URL is unavailable does not fabricate link or crash
    no_src_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "x",
            "source_provider": "local",
            "file_name": "NO_DRIVE_URL_CLEARED.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "",
            "thumbnail_url": "https://lh3.googleusercontent.com/no-drive-thumb",
            "usage_rights_status": "cleared",
            "usage_license": "CC0",
            "copyright_holder": "CWS",
            "rights_source": "Direct Donation",
        },
        headers=reviewer_headers,
    )
    assert no_src_res.status_code == 201
    no_src_id = no_src_res.json()["id"]
    assert client.patch(f"/api/media/{no_src_id}", json={"review_status": "verified"}, headers=reviewer_headers).status_code == 200
    assert client.post(f"/api/media/{no_src_id}/external-use", json={"approved": True}, headers=reviewer_headers).status_code == 200
    no_src_export = client.get(f"/api/media/{no_src_id}/external-export", headers=viewer_headers)
    assert no_src_export.status_code == 200
    assert no_src_export.json()["original_url"] is None

    # 3. Safety guard refuses primary local SQLite database
    try:
        run_safe_upgrade("sqlite:///./cws_archive.db")
        assert False, "Expected ValueError refusing backend/cws_archive.db"
    except ValueError as exc:
        assert "cws_archive.db" in str(exc)

    # 4. Pre-005 DB upgrades safely with verified backup, preserved rows, and indexes
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_ini = os.path.join(backend_dir, "alembic.ini")
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = os.path.join(tmpdir, "neon_sim.db")
        backup_file = os.path.join(tmpdir, "backup.json")
        db_url = f"sqlite:///{db_file}"
        orig_url = settings.DATABASE_URL
        old_env = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = db_url
        settings.DATABASE_URL = db_url
        try:
            cfg = Config(alembic_ini)
            cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
            command.upgrade(cfg, "004_firebase_auth_user_fields")
            eng = create_engine(db_url)
            with eng.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO media (id, drive_file_id, file_name, mime_type, media_type, drive_url, thumbnail_url, "
                    "keywords, usage_rights_status, review_status, ai_analysis_status, ai_categories, is_shared, "
                    "last_synced_at, created_at, updated_at) "
                    "VALUES ('m-sim-1', '1SimDrive01', 'SIM_01.jpg', 'image/jpeg', 'image', "
                    "'https://drive.google.com/file/d/1SimDrive01/view', '', '[]', 'known', 'verified', "
                    "'completed', '[]', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )

            from scripts.verify_and_upgrade_neon import TARGET_HEAD_REVISION

            upgrade_summary = run_safe_upgrade(db_url, backup_path=os.path.join(tmpdir, "backup.json"))
            assert upgrade_summary["success"] is True
            assert upgrade_summary["after"]["current_revision"] == TARGET_HEAD_REVISION
            assert upgrade_summary["after"]["row_counts"]["media"] == 1
            assert os.path.exists(backup_file)

            run_schema_migrations(eng)
            idx_names = {i["name"] for i in inspect(eng).get_indexes("media")}
            assert {"ix_media_parent_folder_id", "ix_media_external_use_status"}.issubset(idx_names)
        finally:
            settings.DATABASE_URL = orig_url
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)
