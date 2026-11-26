import json
import os
import sqlite3
import tempfile
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import Settings, settings
from app.database.base import Base
from app.database.session import (
    create_db_engine,
    get_engine_kwargs,
    normalize_database_url,
)
from app.models.user import User
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.fact import Fact
from scripts.migrate_sqlite_to_postgres import (
    compute_sha256,
    create_verified_backup,
    migrate_database,
)


def test_normalize_database_url_variants():
    """Verify URL normalization across SQLite and PostgreSQL dialect formats."""
    # SQLite relative path
    norm_sqlite = normalize_database_url("sqlite:///./cws_archive.db")
    assert norm_sqlite.startswith("sqlite:////")
    assert norm_sqlite.endswith("backend/cws_archive.db")

    # SQLite memory
    assert normalize_database_url("sqlite:///:memory:") == "sqlite:///:memory:"

    # Legacy Render/Heroku postgres://
    postgres_url = "postgres://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require"
    expected_psycopg2 = "postgresql+psycopg2://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require"
    assert normalize_database_url(postgres_url) == expected_psycopg2

    # Generic postgresql://
    postgresql_url = "postgresql://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require"
    assert normalize_database_url(postgresql_url) == expected_psycopg2

    # Already explicit postgresql+psycopg2://
    assert normalize_database_url(expected_psycopg2) == expected_psycopg2

    # Neon URL pasted with psql prefix or surrounding quotes
    psql_neon = "psql 'postgresql://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require&channel_binding=require'"
    expected_cb = "postgresql+psycopg2://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    assert normalize_database_url(psql_neon) == expected_cb

    # Trailing quote on channel_binding value (causes libpq invalid channel_binding value: "require'")
    quoted_cb = "postgresql://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require&channel_binding=require'"
    assert normalize_database_url(quoted_cb) == expected_cb

    # Empty or invalid channel_binding is stripped while sslmode=require is preserved
    bad_cb = "postgresql://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require&channel_binding=invalid_val"
    assert normalize_database_url(bad_cb) == expected_psycopg2
    empty_cb = "postgresql://user:secret@ep-cool-xyz.region.aws.neon.tech/neondb?sslmode=require&channel_binding="
    assert normalize_database_url(empty_cb) == expected_psycopg2


def test_dialect_specific_engine_kwargs():
    """Verify connection pool and thread configuration for SQLite vs PostgreSQL."""
    sqlite_kwargs = get_engine_kwargs("sqlite:////path/to/db.sqlite")
    assert sqlite_kwargs["pool_pre_ping"] is True
    assert sqlite_kwargs["connect_args"] == {"check_same_thread": False}
    assert "pool_size" not in sqlite_kwargs

    postgres_kwargs = get_engine_kwargs("postgresql+psycopg2://user:pass@host/db")
    assert postgres_kwargs["pool_pre_ping"] is True
    assert postgres_kwargs["pool_recycle"] == 300
    assert postgres_kwargs["pool_size"] == 5
    assert postgres_kwargs["max_overflow"] == 10
    assert "connect_args" not in postgres_kwargs


def test_cors_origins_and_frontend_url_assembly():
    """Verify CORS parsing from strings, JSON lists, and automatic FRONTEND_URL inclusion."""
    s1 = Settings(CORS_ORIGINS="https://cws-archive.vercel.app, https://preview.vercel.app")
    assert "https://cws-archive.vercel.app" in s1.CORS_ORIGINS
    assert "https://preview.vercel.app" in s1.CORS_ORIGINS

    s2 = Settings(CORS_ORIGINS='["https://app.cws.org", "http://localhost:3000"]')
    assert "https://app.cws.org" in s2.CORS_ORIGINS
    assert "http://localhost:3000" in s2.CORS_ORIGINS

    # FRONTEND_URL automatically appended if not in CORS_ORIGINS
    s3 = Settings(FRONTEND_URL="https://cws-new-frontend.vercel.app", CORS_ORIGINS="http://localhost:3000")
    assert "https://cws-new-frontend.vercel.app" in s3.CORS_ORIGINS
    assert "http://localhost:3000" in s3.CORS_ORIGINS


def test_backup_creation_and_integrity_verification():
    """Verify that backup utility produces an integrity-checked SQLite copy."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_src:
        temp_src_path = temp_src.name

    try:
        conn = sqlite3.connect(temp_src_path)
        conn.execute("CREATE TABLE test_sample (id INTEGER PRIMARY KEY, note TEXT)")
        conn.execute("INSERT INTO test_sample (note) VALUES ('test data')")
        conn.commit()
        conn.close()

        backup_path = create_verified_backup(temp_src_path)
        assert os.path.exists(backup_path)
        assert os.path.getsize(backup_path) > 0

        # Verify backup contains the table and data
        bk_conn = sqlite3.connect(backup_path)
        cnt = bk_conn.execute("SELECT count(*) FROM test_sample").fetchone()[0]
        bk_conn.close()
        assert cnt == 1

        # Check sha256 function works
        sha = compute_sha256(backup_path)
        assert len(sha) == 64
    finally:
        if os.path.exists(temp_src_path):
            os.remove(temp_src_path)
        if 'backup_path' in locals() and os.path.exists(backup_path):
            os.remove(backup_path)


def test_sqlite_to_target_migration_end_to_end_and_idempotence():
    """
    Simulates end-to-end migration from a populated SQLite source to a target database.
    Verifies:
    1. All tables created and populated.
    2. Admin account usr-debajyoti is accurately preserved.
    3. Idempotent re-run skips existing records without duplicate key errors.
    """
    with tempfile.NamedTemporaryFile(suffix="_src.db", delete=False) as f_src:
        src_path = f_src.name
    with tempfile.NamedTemporaryFile(suffix="_tgt.db", delete=False) as f_tgt:
        tgt_path = f_tgt.name

    try:
        # 1. Setup Source Database with models
        src_engine = create_engine(f"sqlite:///{src_path}")
        Base.metadata.create_all(bind=src_engine)

        with Session(src_engine) as session:
            session.add(
                User(
                    id="usr-debajyoti",
                    full_name="Debajyoti Ghosh",
                    email="debajyoti0607@gmail.com",
                    role="admin",
                    firebase_uid="fwzhO39KjYPNengdcTiCi3R2z1J3",
                    email_verified=True,
                    organisation="Centre for Wildlife Studies (CWS)",
                    is_active=True,
                    is_activated=True,
                )
            )
            session.add(
                Media(
                    id="med-100",
                    drive_file_id="df-100",
                    file_name="tiger.jpg",
                    mime_type="image/jpeg",
                    media_type="image",
                    drive_url="https://drive/1",
                    thumbnail_url="https://thumb/1",
                    review_status="verified",
                    ai_analysis_status="completed",
                    keywords=["tiger"],
                    ai_categories=["mammal"],
                    is_shared=False,
                )
            )
            session.add(
                MediaTag(
                    id="tag-100",
                    media_id="med-100",
                    tag_name="Bengal Tiger",
                    tag_source="manual",
                    verification_status="verified",
                )
            )
            session.add(
                Fact(
                    id="fact-100",
                    title="Tiger count",
                    fact_value="50 tigers",
                    category="Statistics",
                    reporting_period="2023",
                    source_document_name="Report A",
                    source_url="https://doc",
                    approval_status="approved",
                )
            )
            session.commit()

        with src_engine.begin() as conn:
            conn.execute(
                text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)")
            )
            conn.execute(
                text("INSERT INTO alembic_version (version_num) VALUES ('004_firebase_auth_user_fields')")
            )

        # 1b. Verify Dry-Run against empty target (no schema yet -> 0 target rows, would_insert = 1)
        dry_empty = migrate_database(
            source_sqlite_path=src_path,
            target_url=f"sqlite:///{tgt_path}",
            dry_run=True,
            skip_backup=True,
        )
        assert dry_empty["success"] is True
        for res in dry_empty["table_results"]:
            if res["source_rows"] > 0:
                assert res["target_rows"] == 0
                assert res["would_insert"] == res["source_rows"]
                assert res["skipped"] == 0
                assert res["status"] == "NO_SCHEMA"

        # 2. Run Migration Pass 1
        summary1 = migrate_database(
            source_sqlite_path=src_path,
            target_url=f"sqlite:///{tgt_path}",
            dry_run=False,
            skip_backup=True,
        )

        assert summary1["success"] is True
        assert summary1["admin_verified"] is True
        assert summary1["admin_details"]["email"] == "debajyoti0607@gmail.com"
        assert summary1["admin_details"]["role"] == "admin"
        assert summary1["admin_details"]["firebase_uid"] == "fwzhO39KjYPNengdcTiCi3R2z1J3"

        # Check target counts match source
        tgt_engine = create_engine(f"sqlite:///{tgt_path}")
        with tgt_engine.connect() as conn:
            u_count = conn.execute(text("SELECT count(*) FROM users")).fetchone()[0]
            m_count = conn.execute(text("SELECT count(*) FROM media")).fetchone()[0]
            t_count = conn.execute(text("SELECT count(*) FROM media_tags")).fetchone()[0]
            f_count = conn.execute(text("SELECT count(*) FROM facts")).fetchone()[0]
            av_count = conn.execute(text("SELECT count(*) FROM alembic_version")).fetchone()[0]
            assert u_count == 1
            assert m_count == 1
            assert t_count == 1
            assert f_count == 1
            assert av_count == 1

        # 3. Run Migration Pass 2 (Idempotency test)
        summary2 = migrate_database(
            source_sqlite_path=src_path,
            target_url=f"sqlite:///{tgt_path}",
            dry_run=False,
            skip_backup=True,
        )
        assert summary2["success"] is True
        # All records should have been skipped, 0 inserted
        for res in summary2["table_results"]:
            assert res["inserted"] == 0
            if res["source_rows"] > 0:
                assert res["skipped"] == res["source_rows"]

        # 4. Verify Dry-Run against populated target (should report target_rows == source_rows, would_insert == 0, skipped == source_rows)
        dry_full = migrate_database(
            source_sqlite_path=src_path,
            target_url=f"sqlite:///{tgt_path}",
            dry_run=True,
            skip_backup=True,
        )
        assert dry_full["success"] is True
        assert dry_full["admin_verified"] is True
        for res in dry_full["table_results"]:
            if res["source_rows"] > 0:
                assert res["target_rows"] == res["source_rows"]
                assert res["would_insert"] == 0
                assert res["skipped"] == res["source_rows"]
                assert res["status"] == "MATCH"

    finally:
        if os.path.exists(src_path):
            os.remove(src_path)
        if os.path.exists(tgt_path):
            os.remove(tgt_path)


def test_frontend_vercel_json_configuration():
    """Verify that frontend/vercel.json exists and specifies React SPA rewrites."""
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
    vercel_path = os.path.join(frontend_dir, "vercel.json")

    assert os.path.exists(vercel_path), "frontend/vercel.json must exist"
    with open(vercel_path) as f:
        config = json.load(f)

    assert "rewrites" in config
    spa_rewrite = next((r for r in config["rewrites"] if r.get("destination") == "/index.html"), None)
    assert spa_rewrite is not None, "frontend/vercel.json must route traffic to /index.html"


def test_render_blueprint_yaml_configuration():
    """Verify that render.yaml exists and defines web service configuration."""
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    render_yaml_path = os.path.join(root_dir, "render.yaml")

    assert os.path.exists(render_yaml_path), "render.yaml must exist at repository root"
    with open(render_yaml_path) as f:
        content = f.read()

    assert "type: web" in content
    assert "name: cws-smart-archive-api" in content
    assert "healthCheckPath: /api/health" in content
    assert "DATABASE_URL" in content
    assert "CORS_ORIGINS" in content
    assert "ADMIN_EMAIL" in content
    assert "ADMIN_FIREBASE_UID" in content
    assert "GOOGLE_CLIENT_ID" in content
    assert "GOOGLE_CLIENT_SECRET" in content
    assert "GOOGLE_DRIVE_REDIRECT_URI" in content
    assert "ENCRYPTION_KEY" in content


def test_admin_sync_lockout_prevention_with_configured_settings(client, db_session):
    """
    Verify that when settings.ADMIN_EMAIL and settings.ADMIN_FIREBASE_UID are configured,
    an incoming authentication for that admin is safely synchronized without 409 error.
    """
    from tests.conftest import make_test_firebase_token

    # Pre-create or fetch debajyoti user
    admin_user = db_session.query(User).filter(User.email == "debajyoti0607@gmail.com").first()
    if not admin_user:
        admin_user = User(
            id="usr-debajyoti-test",
            email="debajyoti0607@gmail.com",
            full_name="Debajyoti Ghosh",
            role="admin",
            firebase_uid="fwzhO39KjYPNengdcTiCi3R2z1J3",
            is_active=True,
            is_activated=True,
        )
        db_session.add(admin_user)
        db_session.commit()

    fb_token = make_test_firebase_token("fwzhO39KjYPNengdcTiCi3R2z1J3", "debajyoti0607@gmail.com", email_verified=True)
    res = client.post("/api/auth/firebase/sync", headers={"Authorization": f"Bearer {fb_token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["email"] == "debajyoti0607@gmail.com"
    assert data["user"]["role"] == "admin"
    assert data["user"]["firebase_uid"] == "fwzhO39KjYPNengdcTiCi3R2z1J3"
