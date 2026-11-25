import json
import os
import tempfile
from types import SimpleNamespace
from alembic import command
from alembic.config import Config
from google.auth.exceptions import DefaultCredentialsError
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.activity_log import ActivityLog
from app.models.media import Media
from app.models.user import User
from scripts.link_firebase_user import run_cli
from tests.conftest import make_test_firebase_token


def _fb_user_record(uid: str, email: str, email_verified: bool = True, disabled: bool = False):
    return SimpleNamespace(uid=uid, email=email, email_verified=email_verified, disabled=disabled)


def test_safe_account_linking_prevents_auto_merge_on_email_match(
    client, db_session, admin_headers, viewer_headers, monkeypatch
):
    """
    Phase 5 rule: Existing workspace account without firebase_uid must NOT be auto-merged
    solely because email matches. Admin linking resolves and verifies Firebase identity server-side.
    """
    import app.core.firebase as fb_mod

    precreated = User(
        id="usr-precreated-99",
        firebase_uid=None,
        full_name="Precreated Ecologist",
        email="ecologist@cwsindia.org",
        email_verified=False,
        role="reviewer",
        is_active=True,
        is_activated=True,
    )
    db_session.add(precreated)
    db_session.commit()

    # Non-matching UID with same email -> 409 ACCOUNT_LINK_REQUIRED (no silent auto-merge!)
    fb_token = make_test_firebase_token("fb-uid-eco-99", "ecologist@cwsindia.org", email_verified=True)
    sync_fail = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {fb_token}"})
    assert sync_fail.status_code == 409
    assert sync_fail.json()["error_code"] == "ACCOUNT_LINK_REQUIRED"

    # Viewer cannot link accounts
    assert (
        client.post(
            "/api/auth/firebase/link",
            json={"user_id": "usr-precreated-99"},
            headers=viewer_headers,
        ).status_code
        == 403
    )

    # Supplying manual firebase_uid in request payload is rejected (422)
    assert (
        client.post(
            "/api/auth/firebase/link",
            json={"user_id": "usr-precreated-99", "firebase_uid": "fb-uid-eco-99"},
            headers=admin_headers,
        ).status_code
        == 422
    )

    # Mock Firebase Admin SDK server-side lookup by target user's email
    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-uid-eco-99", email, email_verified=True),
    )

    # Admin explicitly links verified Firebase identity -> preserves reviewer role
    link_ok = client.post(
        "/api/auth/firebase/link",
        json={"user_id": "usr-precreated-99"},
        headers=admin_headers,
    )
    assert link_ok.status_code == 200
    assert link_ok.json()["firebase_uid"] == "fb-uid-eco-99"
    assert link_ok.json()["role"] == "reviewer"

    # Now sync succeeds and updates last_login while preserving reviewer role
    sync_ok = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {fb_token}"})
    assert sync_ok.status_code == 200
    assert sync_ok.json()["user"]["role"] == "reviewer"
    assert sync_ok.json()["user"]["last_login"] is not None
    assert sync_ok.json()["permissions"]["canApproveFacts"] is True


def test_last_login_only_updated_on_explicit_sync_not_regular_requests(client, db_session):
    """Verify /api/auth/me or /api/media does not mutate last_login on every request."""
    fb_token = make_test_firebase_token("fb-login-ts-1", "login.ts@cwsindia.org", email_verified=True, name="Login Ts")
    sync_res = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {fb_token}"})
    assert sync_res.status_code == 200
    initial_last_login = sync_res.json()["user"]["last_login"]
    assert initial_last_login is not None

    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {fb_token}"})
    assert me_res.status_code == 200
    assert me_res.json()["user"]["last_login"] == initial_last_login


def test_google_provider_respects_actual_email_verified_claim(client):
    """Google-authenticated users follow Firebase's actual email_verified boolean."""
    google_verified = make_test_firebase_token(
        "fb-google-verified",
        "g.verified@cwsindia.org",
        email_verified=True,
        name="Google User",
        provider="google.com",
    )
    res_ok = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {google_verified}"})
    assert res_ok.status_code == 200
    assert res_ok.json()["user"]["email_verified"] is True

    google_unverified = make_test_firebase_token(
        "fb-google-unverified",
        "g.unverified@cwsindia.org",
        email_verified=False,
        name="Unverified Google",
        provider="google.com",
    )
    res_blocked = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {google_unverified}"})
    assert res_blocked.status_code == 403
    assert res_blocked.json()["error_code"] == "EMAIL_NOT_VERIFIED"


def test_missing_firebase_config_fails_safely(client, monkeypatch):
    monkeypatch.setattr(settings, "FIREBASE_PROJECT_ID", "")
    # Force re-check when no apps exist
    import app.core.firebase as fb_mod
    monkeypatch.setattr(fb_mod.firebase_admin, "_apps", {})
    res = client.get("/api/auth/me", headers={"Authorization": "Bearer any.token.value"})
    assert res.status_code == 503
    assert res.json()["error_code"] == "FIREBASE_CONFIGURATION_ERROR"


def test_public_cert_fallback_when_check_revoked_false_and_no_service_account(monkeypatch):
    """When FIREBASE_CHECK_REVOKED=False and no ADC/service-account JSON is set, uses Google public x509 verifier."""
    import app.core.firebase as fb_mod
    from google.auth.exceptions import DefaultCredentialsError

    def _raise_default_creds(*args, **kwargs):
        raise DefaultCredentialsError("No ADC")

    def _mock_public_verify(token, request, audience=None):
        assert audience == "cws-smart-archive-67bb9"
        return {
            "sub": "fb-public-uid-1",
            "email": "public.user@cwsindia.org",
            "email_verified": True,
        }

    monkeypatch.setattr(settings, "FIREBASE_PROJECT_ID", "cws-smart-archive-67bb9")
    monkeypatch.setattr(settings, "FIREBASE_CHECK_REVOKED", False)
    monkeypatch.setattr(fb_mod.firebase_auth, "verify_id_token", _raise_default_creds)
    monkeypatch.setattr(fb_mod.google_id_token, "verify_firebase_token", _mock_public_verify)

    claims = fb_mod.verify_firebase_id_token("dummy.jwt.token")
    assert claims["uid"] == "fb-public-uid-1"
    assert claims["email_verified"] is True


def test_alembic_004_firebase_columns_from_scratch():
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_ini = os.path.join(backend_dir, "alembic.ini")
    with tempfile.NamedTemporaryFile(suffix=".db") as tmp_db:
        db_url = f"sqlite:///{tmp_db.name}"
        orig_url = settings.DATABASE_URL
        settings.DATABASE_URL = db_url
        try:
            cfg = Config(alembic_ini)
            cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
            command.upgrade(cfg, "head")
        finally:
            settings.DATABASE_URL = orig_url

        insp = inspect(create_engine(db_url))
        user_cols = {c["name"] for c in insp.get_columns("users")}
        assert {"firebase_uid", "email_verified", "last_login"}.issubset(user_cols)


def test_linking_fails_closed_without_admin_credentials(client, db_session, admin_headers, monkeypatch):
    import app.core.firebase as fb_mod

    db_session.add(
        User(
            id="usr-fail-closed",
            firebase_uid=None,
            full_name="Fail Closed Target",
            email="fail.closed@cwsindia.org",
            role="editor",
            is_active=True,
            is_activated=True,
        )
    )
    db_session.commit()

    def _raise_no_creds(*args, **kwargs):
        raise DefaultCredentialsError("No Firebase Admin credentials configured")

    monkeypatch.setattr(fb_mod.firebase_auth, "get_user_by_email", _raise_no_creds)

    res = client.post("/api/auth/firebase/link", json={"user_id": "usr-fail-closed"}, headers=admin_headers)
    assert res.status_code == 503
    assert res.json()["error_code"] == "FIREBASE_CONFIGURATION_ERROR"

    db_session.expire_all()
    row = db_session.query(User).filter(User.id == "usr-fail-closed").first()
    assert row is not None and row.firebase_uid is None


def test_linking_rejects_unauthorized_roles_and_manual_register_uid(
    client, db_session, admin_headers, viewer_headers, editor_headers, reviewer_headers
):
    db_session.add(
        User(
            id="usr-target-unauth",
            firebase_uid=None,
            full_name="Target Account",
            email="target.unauth@cwsindia.org",
            role="viewer",
            is_active=True,
            is_activated=True,
        )
    )
    db_session.commit()

    for headers in (viewer_headers, editor_headers, reviewer_headers):
        res = client.post("/api/auth/firebase/link", json={"user_id": "usr-target-unauth"}, headers=headers)
        assert res.status_code == 403

    # Manual firebase_uid during /api/auth/register is blocked even for admins
    reg_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Manual UID Attempt",
            "email": "manual.uid@cwsindia.org",
            "role": "viewer",
            "firebase_uid": "forged-uid-123",
        },
        headers=admin_headers,
    )
    assert reg_res.status_code == 422


def test_linking_rejects_unverified_mismatched_and_disabled_firebase_user(
    client, db_session, admin_headers, monkeypatch
):
    import app.core.firebase as fb_mod

    db_session.add(
        User(
            id="usr-verify-checks",
            firebase_uid=None,
            full_name="Verify Checks",
            email="verify.checks@cwsindia.org",
            role="editor",
            is_active=True,
            is_activated=True,
        )
    )
    db_session.commit()

    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-unverified", email, email_verified=False),
    )
    res_unverified = client.post("/api/auth/firebase/link", json={"user_id": "usr-verify-checks"}, headers=admin_headers)
    assert res_unverified.status_code == 403
    assert res_unverified.json()["error_code"] == "EMAIL_NOT_VERIFIED"

    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-mismatch", "someone.else@cwsindia.org", email_verified=True),
    )
    res_mismatch = client.post("/api/auth/firebase/link", json={"user_id": "usr-verify-checks"}, headers=admin_headers)
    assert res_mismatch.status_code == 422

    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-disabled", email, email_verified=True, disabled=True),
    )
    res_disabled = client.post("/api/auth/firebase/link", json={"user_id": "usr-verify-checks"}, headers=admin_headers)
    assert res_disabled.status_code == 401

    db_session.expire_all()
    assert db_session.query(User).filter(User.id == "usr-verify-checks").first().firebase_uid is None


def test_linking_rejects_case_insensitive_duplicate_emails(
    client, db_session, admin_headers, monkeypatch
):
    import app.core.firebase as fb_mod

    db_session.add_all(
        [
            User(
                id="usr-dup-1",
                firebase_uid=None,
                full_name="Dup One",
                email="dup.eco@cwsindia.org",
                role="editor",
                is_active=True,
                is_activated=True,
            ),
            User(
                id="usr-dup-2",
                firebase_uid=None,
                full_name="Dup Two",
                email="Dup.Eco@cwsindia.org",
                role="viewer",
                is_active=True,
                is_activated=True,
            ),
        ]
    )
    db_session.commit()

    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-uid-dup", email, email_verified=True),
    )

    res = client.post("/api/auth/firebase/link", json={"user_id": "usr-dup-1"}, headers=admin_headers)
    assert res.status_code == 422
    assert "single unique" in res.json()["message"].lower()

    # Sync with uppercase email variant still refuses silent auto-merge (409)
    dup_token = make_test_firebase_token("fb-uid-dup", "DUP.ECO@cwsindia.org", email_verified=True)
    sync_res = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {dup_token}"})
    assert sync_res.status_code == 409

    db_session.expire_all()
    assert db_session.query(User).filter(User.id == "usr-dup-1").first().firebase_uid is None
    assert db_session.query(User).filter(User.id == "usr-dup-2").first().firebase_uid is None


def test_linking_rejects_inactive_accounts_and_conflicting_uids(
    client, db_session, admin_headers, monkeypatch
):
    import app.core.firebase as fb_mod

    db_session.add_all(
        [
            User(
                id="usr-existing-linked",
                firebase_uid="fb-existing-1",
                full_name="Existing Linked",
                email="existing.linked@cwsindia.org",
                role="editor",
                is_active=True,
                is_activated=True,
            ),
            User(
                id="usr-target-conflict",
                firebase_uid=None,
                full_name="Target Conflict",
                email="target.conflict@cwsindia.org",
                role="reviewer",
                is_active=True,
                is_activated=True,
            ),
        ]
    )
    db_session.commit()

    # Inactive user from conftest (test-usr-inactive) cannot be linked
    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-inactive-new", email, email_verified=True),
    )
    res_inactive = client.post("/api/auth/firebase/link", json={"user_id": "test-usr-inactive"}, headers=admin_headers)
    assert res_inactive.status_code == 422

    # Target already linked to a different UID -> 409 conflict
    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-other-uid", email, email_verified=True),
    )
    res_target_conflict = client.post(
        "/api/auth/firebase/link",
        json={"user_id": "usr-existing-linked"},
        headers=admin_headers,
    )
    assert res_target_conflict.status_code == 409

    # UID already owned by another workspace user -> 409 conflict
    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-existing-1", email, email_verified=True),
    )
    res_uid_taken = client.post(
        "/api/auth/firebase/link",
        json={"user_id": "usr-target-conflict"},
        headers=admin_headers,
    )
    assert res_uid_taken.status_code == 409

    db_session.expire_all()
    assert db_session.query(User).filter(User.id == "usr-existing-linked").first().firebase_uid == "fb-existing-1"
    assert db_session.query(User).filter(User.id == "usr-target-conflict").first().firebase_uid is None


def test_linking_preserves_existing_admin_privileges_and_relationships(
    client, db_session, admin_headers, monkeypatch
):
    import app.core.firebase as fb_mod

    admin_target = User(
        id="usr-admin-preserve",
        firebase_uid=None,
        full_name="Senior Admin Preserve",
        email="senior.admin@cwsindia.org",
        role="admin",
        title="Director of Conservation Tech",
        organisation="Centre for Wildlife Studies (CWS)",
        is_active=True,
        is_activated=True,
    )
    owned_media = Media(
        id="med-owned-admin",
        drive_file_id="drv-owned-admin",
        file_name="ADMIN_ASSET.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://example.com/admin.jpg",
        thumbnail_url="https://example.com/admin-thumb.jpg",
        owner_user_id="usr-admin-preserve",
    )
    db_session.add_all([admin_target, owned_media])
    db_session.commit()

    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda email, app=None: _fb_user_record("fb-uid-senior-admin", email, email_verified=True),
    )

    res = client.post("/api/auth/firebase/link", json={"user_id": "usr-admin-preserve"}, headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == "usr-admin-preserve"
    assert body["role"] == "admin"
    assert body["title"] == "Director of Conservation Tech"
    assert body["firebase_uid"] == "fb-uid-senior-admin"

    # Login sync must preserve admin role and permissions, and preserve media ownership
    senior_token = make_test_firebase_token("fb-uid-senior-admin", "senior.admin@cwsindia.org", email_verified=True)
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {senior_token}"})
    assert me_res.status_code == 200
    assert me_res.json()["user"]["role"] == "admin"
    assert me_res.json()["permissions"]["canManageUsers"] is True
    assert me_res.json()["permissions"]["canManageSettings"] is True

    db_session.expire_all()
    assert db_session.query(Media).filter(Media.id == "med-owned-admin").first().owner_user_id == "usr-admin-preserve"
    audit = (
        db_session.query(ActivityLog)
        .filter(ActivityLog.entity_id == "usr-admin-preserve", ActivityLog.action == "firebase_linked")
        .first()
    )
    assert audit is not None

    # Existing debajyoti admin fixture remains intact
    deb_token = make_test_firebase_token("fb-uid-debajyoti", "debajyoti0607@gmail.com", email_verified=True)
    deb_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {deb_token}"})
    assert deb_me.status_code == 200
    assert deb_me.json()["user"]["role"] == "admin"


def test_cli_link_firebase_user_hardening_and_dry_run(db_session, monkeypatch):
    import app.core.firebase as fb_mod

    cli_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=db_session.get_bind())

    db_session.add(
        User(
            id="usr-cli-target",
            firebase_uid=None,
            full_name="CLI Target",
            email="cli.target@cwsindia.org",
            role="admin",
            is_active=True,
            is_activated=True,
        )
    )
    db_session.commit()

    # Fail closed if authorizing admin is non-admin or missing
    assert run_cli(["cli.target@cwsindia.org", "--admin-email", "viewer.test@cwsindia.org"], db_factory=cli_session_factory) == 1
    assert run_cli(["cli.target@cwsindia.org", "--admin-email", "missing@cwsindia.org"], db_factory=cli_session_factory) == 1

    # Fail closed if Firebase Admin SDK cannot verify
    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user_by_email",
        lambda *args, **kwargs: (_ for _ in ()).throw(DefaultCredentialsError("No ADC")),
    )
    assert run_cli(["cli.target@cwsindia.org", "--admin-email", "krithi.test@cwsindia.org"], db_factory=cli_session_factory) == 1

    # Mock verified Firebase lookup -> --dry-run must NOT mutate DB
    monkeypatch.setattr(
        fb_mod.firebase_auth,
        "get_user",
        lambda uid, app=None: _fb_user_record(uid, "cli.target@cwsindia.org", email_verified=True),
    )
    assert (
        run_cli(
            [
                "cli.target@cwsindia.org",
                "--admin-email",
                "krithi.test@cwsindia.org",
                "--firebase-uid",
                "fb-cli-verified-1",
                "--dry-run",
            ],
            db_factory=cli_session_factory,
        )
        == 0
    )
    db_session.expire_all()
    assert db_session.query(User).filter(User.id == "usr-cli-target").first().firebase_uid is None

    # Execute actual CLI link -> persists UID, preserves admin role, writes audit log
    assert (
        run_cli(
            [
                "cli.target@cwsindia.org",
                "--admin-email",
                "krithi.test@cwsindia.org",
                "--firebase-uid",
                "fb-cli-verified-1",
            ],
            db_factory=cli_session_factory,
        )
        == 0
    )
    db_session.expire_all()
    linked = db_session.query(User).filter(User.id == "usr-cli-target").first()
    assert linked is not None
    assert linked.firebase_uid == "fb-cli-verified-1"
    assert linked.role == "admin"
    audit = db_session.query(ActivityLog).filter(ActivityLog.entity_id == "usr-cli-target", ActivityLog.action == "firebase_linked").first()
    assert audit is not None and audit.user_id == "test-usr-admin"


def test_sync_uid_mismatch_on_linked_email_never_overwrites_or_duplicates(client, db_session):
    """When an email already maps to a linked user with another UID, 409 reports mismatch and preserves data."""
    mismatched_token = make_test_firebase_token(
        "fb-uid-impostor-mismatch",
        "debajyoti0607@gmail.com",
        email_verified=True,
    )
    res = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {mismatched_token}"})
    assert res.status_code == 409
    assert res.json()["error_code"] == "ACCOUNT_LINK_REQUIRED"
    assert "different firebase uid" in res.json()["message"].lower()

    db_session.expire_all()
    users = db_session.query(User).filter(User.email == "debajyoti0607@gmail.com").all()
    assert len(users) == 1
    assert users[0].firebase_uid == "fb-uid-debajyoti"
    assert users[0].role == "admin"
