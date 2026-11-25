import os
import tempfile
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.models.media import Media
from app.models.fact import Fact


def test_unauthenticated_and_spoofed_headers_rejected(client):
    """Unauthenticated requests and spoofed X-User-* headers must return 401."""
    endpoints = [
        "/api/auth/me",
        "/api/media",
        "/api/facts",
        "/api/dashboard/stats",
        "/api/activity",
        "/api/search?q=tiger",
    ]
    spoofed_headers = {
        "X-User-Role": "admin",
        "X-User-Id": "test-usr-admin",
        "X-User-Email": "krithi.test@cwsindia.org",
    }
    for ep in endpoints:
        res_no_auth = client.get(ep)
        assert res_no_auth.status_code == 401, f"Expected 401 on {ep} without auth"
        assert res_no_auth.json()["error_code"] == "UNAUTHORIZED"

        res_spoofed = client.get(ep, headers=spoofed_headers)
        assert res_spoofed.status_code == 401, f"Expected 401 on {ep} with spoofed headers"


def test_user_management_admin_only_pagination_and_status(client, admin_headers, reviewer_headers, editor_headers, viewer_headers):
    """User listing, filtering, pagination, and status toggling are Admin-only."""
    for non_admin in (reviewer_headers, editor_headers, viewer_headers):
        assert client.get("/api/auth/users", headers=non_admin).status_code == 403
        assert client.patch("/api/auth/users/test-usr-viewer/status", json={"is_active": False}, headers=non_admin).status_code == 403

    # Admin lists with role filter, search, and pagination
    res = client.get("/api/auth/users?role=viewer&page=1&page_size=5&sort_by=name_asc", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["total"] >= 1
    assert all(u["role"] == "viewer" for u in data["items"])

    # Admin deactivates viewer, then viewer's token is rejected
    status_res = client.patch(
        "/api/auth/users/test-usr-viewer/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert status_res.status_code == 200
    assert status_res.json()["is_active"] is False

    blocked = client.get("/api/auth/me", headers=viewer_headers)
    assert blocked.status_code == 401


def test_profile_update_logs_activity(client, editor_headers):
    res = client.patch(
        "/api/auth/profile",
        json={"title": "Senior Outreach Coordinator"},
        headers=editor_headers,
    )
    assert res.status_code == 200
    assert res.json()["user"]["title"] == "Senior Outreach Coordinator"

    act = client.get("/api/activity?action=profile_updated", headers=editor_headers)
    assert act.status_code == 200
    assert any(item["action"] == "profile_updated" for item in act.json()["items"])


def test_private_media_scope_isolation_across_endpoints(client, db_session, admin_headers, editor_headers, reviewer_headers, viewer_headers):
    """Private unshared media owned by Editor must not leak to Reviewer or Viewer."""
    private_media = Media(
        id="med-private-editor-1",
        drive_file_id="drv-priv-001",
        file_name="Secret_Tiger_Nest.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/drv-priv-001",
        thumbnail_url="https://drive.google.com/thumbnail?id=drv-priv-001",
        species_common="Bengal Tiger",
        review_status="pending",
        usage_rights_status="known",
        owner_user_id="test-usr-editor",
        is_shared=False,
    )
    db_session.add(private_media)
    db_session.commit()

    # Owner and Admin can access
    assert client.get("/api/media/med-private-editor-1", headers=editor_headers).status_code == 200
    assert client.get("/api/media/med-private-editor-1", headers=admin_headers).status_code == 200

    # Reviewer and Viewer are denied direct access & tags breakdown
    for other in (reviewer_headers, viewer_headers):
        assert client.get("/api/media/med-private-editor-1", headers=other).status_code == 403
        assert client.get("/api/media/med-private-editor-1/tags", headers=other).status_code == 403

    # Reviewer cannot modify or trigger AI on Editor's private asset
    assert client.patch("/api/media/med-private-editor-1", json={"location": "X"}, headers=reviewer_headers).status_code == 403
    assert client.post("/api/ai/tag/med-private-editor-1", headers=reviewer_headers).status_code == 403

    # Reviewer's global search, dashboard recent-media, and AI reviews queue do not expose it
    search_res = client.get("/api/search?q=Secret_Tiger_Nest", headers=reviewer_headers)
    assert search_res.status_code == 200
    assert len(search_res.json()["media"]) == 0

    recent_res = client.get("/api/dashboard/recent-media", headers=reviewer_headers)
    assert all(m["id"] != "med-private-editor-1" for m in recent_res.json())

    ai_queue = client.get("/api/ai/reviews", headers=reviewer_headers)
    assert all(m["id"] != "med-private-editor-1" for m in ai_queue.json())

    # Viewer cannot access AI reviews queue at all
    assert client.get("/api/ai/reviews", headers=viewer_headers).status_code == 403


def test_viewer_fact_scope_enforcement(client, db_session, viewer_headers):
    """Viewers can only view approved facts, even when querying by ID or filtering."""
    pending_fact = Fact(
        id="fact-pending-secret",
        title="Draft Population Estimate",
        fact_value="120 individuals",
        category="Statistics",
        reporting_period="2025",
        source_document_name="Internal Draft",
        source_url="https://drive.google.com/draft",
        approval_status="pending",
        created_by="M. Sharma",
    )
    approved_fact = Fact(
        id="fact-approved-public",
        title="Published Corridor Count",
        fact_value="12 corridors",
        category="Conservation",
        reporting_period="2024",
        source_document_name="Annual Report 2024",
        source_url="https://drive.google.com/report",
        approval_status="approved",
        created_by="M. Sharma",
        approved_by="Dr. V. Menon",
    )
    db_session.add_all([pending_fact, approved_fact])
    db_session.commit()

    # Even if viewer passes approval_status=pending, only approved facts are returned
    list_res = client.get("/api/facts?approval_status=pending", headers=viewer_headers)
    assert list_res.status_code == 200
    ids = [f["id"] for f in list_res.json()["items"]]
    assert "fact-pending-secret" not in ids

    # Direct access to pending fact by ID is forbidden for viewer
    assert client.get("/api/facts/fact-pending-secret", headers=viewer_headers).status_code == 403
    assert client.get("/api/facts/fact-approved-public", headers=viewer_headers).status_code == 200

    # Dashboard recent-facts only returns approved facts for viewer
    recent_facts = client.get("/api/dashboard/recent-facts", headers=viewer_headers)
    assert recent_facts.status_code == 200
    assert all(f["approval_status"] == "approved" for f in recent_facts.json())


def test_alembic_migrations_from_scratch():
    """Verify Alembic 001 -> 002 runs cleanly on a fresh SQLite database."""
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_ini = os.path.join(backend_dir, "alembic.ini")

    with tempfile.NamedTemporaryFile(suffix=".db") as tmp_db:
        db_url = f"sqlite:///{tmp_db.name}"
        old_env = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = db_url
        try:
            # Reload settings or pass url via config
            from app.core.config import settings
            orig_url = settings.DATABASE_URL
            settings.DATABASE_URL = db_url
            try:
                cfg = Config(alembic_ini)
                cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
                command.upgrade(cfg, "head")
            finally:
                settings.DATABASE_URL = orig_url
        finally:
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)

        check_engine = create_engine(db_url)
        insp = inspect(check_engine)
        tables = set(insp.get_table_names())
        assert {"users", "media", "media_tags", "facts", "fact_versions", "activity_logs", "sync_logs", "drive_connections"}.issubset(tables)
        user_cols = {c["name"] for c in insp.get_columns("users")}
        assert {"organisation", "hashed_password", "activation_token", "is_activated"}.issubset(user_cols)
        media_cols = {c["name"] for c in insp.get_columns("media")}
        assert {"owner_user_id", "drive_connection_id", "is_shared"}.issubset(media_cols)
