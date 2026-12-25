import os
import tempfile
from unittest.mock import MagicMock, patch

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.core.config import settings
from app.models.activity_log import ActivityLog
from app.models.fact import Fact
from app.models.media import Media
from app.models.media_tag import MediaTag


def _create_and_approve_fact(
    client,
    creator_headers,
    approver_headers,
    *,
    title: str,
    fact_value: str,
    category: str = "Statistics",
    reporting_period: str = "2024",
    source_document_name: str = "CWS Annual Report 2024",
    source_drive_file_id: str | None = "1Phase345ValidDoc01",
    source_url: str = "https://drive.google.com/file/d/1Phase345ValidDoc01/view",
    source_published_at: str | None = "2024-07-15",
    source_modified_at: str | None = "2024-08-01T10:30:00Z",
    source_indexed_at: str | None = "2024-08-05T12:00:00Z",
    supporting_excerpt: str | None = None,
) -> dict:
    payload = {
        "title": title,
        "fact_value": fact_value,
        "description": f"Approved summary for {title}",
        "category": category,
        "reporting_period": reporting_period,
        "source_document_name": source_document_name,
        "source_url": source_url,
    }
    if source_drive_file_id is not None:
        payload["source_drive_file_id"] = source_drive_file_id
    if source_published_at is not None:
        payload["source_published_at"] = source_published_at
    if source_modified_at is not None:
        payload["source_modified_at"] = source_modified_at
    if source_indexed_at is not None:
        payload["source_indexed_at"] = source_indexed_at
    if supporting_excerpt is not None:
        payload["supporting_excerpt"] = supporting_excerpt

    res = client.post("/api/facts", json=payload, headers=creator_headers)
    assert res.status_code == 201, res.text
    fact_id = res.json()["id"]

    app_res = client.post(f"/api/facts/{fact_id}/approve", headers=approver_headers)
    assert app_res.status_code == 200, app_res.text
    return app_res.json()


def test_phase3_supported_answer_traceability_and_unapproved_isolation(
    client, editor_headers, reviewer_headers, viewer_headers, db_session
):
    """
    Phase 3:
    - Approved fact yields evidence_status='supported', separated documented_facts & answer_summary,
      no misleading numeric confidence score, and consistent /api/facts/ask + /api/search/ask behavior.
    - Pending facts & unverified AI tags never become approved factual sources.
    - Unshared private media never leaks to unauthorized viewers; restricted media keeps rights warning.
    """
    fact = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Nilgiri Tahr Habitat Monitoring 2024",
        fact_value="428 Nilgiri tahr individuals recorded across Eravikulam transects.",
        reporting_period="2024",
        source_document_name="Nilgiri Tahr Baseline Survey 2024",
        source_drive_file_id="1TahrSurveyDoc2024",
        source_url="https://drive.google.com/file/d/1TahrSurveyDoc2024/view",
        supporting_excerpt="Section 3.2: Total direct count = 428 individuals.",
    )

    # Create unapproved pending fact + unverified AI media on different topics
    pend_res = client.post(
        "/api/facts",
        json={
            "title": "Snow Leopard Draft Survey 2025",
            "fact_value": "Estimated 19 snow leopards in draft log.",
            "category": "Conservation",
            "reporting_period": "2025",
            "source_document_name": "Unreviewed Draft Notes",
            "source_url": "https://drive.google.com/file/d/1DraftLeopard/view",
        },
        headers=editor_headers,
    )
    assert pend_res.status_code == 201

    private_media = Media(
        id="med-p3-private-dholes",
        drive_file_id="1PrivateDholeMedia99",
        file_name="PRIVATE_DHOLE_PACK.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1PrivateDholeMedia99/view",
        thumbnail_url="",
        species_common="Asiatic Wild Dog Dhole",
        location="Secret Private Den",
        review_status="verified",
        owner_user_id="test-usr-editor",
        is_shared=False,
    )
    restricted_shared_media = Media(
        id="med-p3-restr-shared-tahr",
        drive_file_id="1SharedRestrTahr88",
        file_name="RESTRICTED_TAHR_PHOTO.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1SharedRestrTahr88/view",
        thumbnail_url="",
        species_common="Nilgiri Tahr",
        location="Eravikulam Plateau",
        description="Field voucher photo of Nilgiri Tahr.",
        review_status="verified",
        usage_rights_status="restricted",
        usage_restrictions="Internal research only.",
        owner_user_id="test-usr-editor",
        is_shared=True,
    )
    db_session.add_all([private_media, restricted_shared_media])
    db_session.add(
        MediaTag(
            id="tag-p3-restr-tahr",
            media_id="med-p3-restr-tahr",
            tag_name="Nilgiri Tahr",
            tag_source="ai",
            verification_status="verified",
        )
    )
    db_session.commit()

    # Supported query via /api/search/ask and /api/facts/ask
    for ep in ("/api/search/ask", "/api/facts/ask"):
        qa = client.post(
            ep,
            json={"question": "How many Nilgiri tahr were recorded in Eravikulam in 2024?"},
            headers=viewer_headers,
        )
        assert qa.status_code == 200
        body = qa.json()
        assert body["evidence_status"] == "supported"
        assert body["sufficient_evidence"] is True
        assert "confidence" not in body
        assert any(fact["id"] in c["source_ids"] for c in body["documented_facts"])
        assert "428 Nilgiri tahr" in body["answer_summary"]
        media_src = next((s for s in body["sources"] if s["source_id"] == "med-p3-restr-shared-tahr"), None)
        assert media_src is not None
        assert media_src["usage_rights_status"] == "restricted"
        assert media_src["external_use_status"] == "blocked"
        # External export stays blocked even though internal research retrieved it
        assert client.get("/api/media/med-p3-restr-shared-tahr/external-export", headers=viewer_headers).status_code == 422

    # Unapproved pending fact must NOT answer as verified fact
    qa_pend_viewer = client.post(
        "/api/search/ask",
        json={"question": "How many snow leopards in draft survey 2025?"},
        headers=viewer_headers,
    )
    assert qa_pend_viewer.status_code == 200
    assert qa_pend_viewer.json()["sufficient_evidence"] is False
    assert "Unreviewed Draft Notes" not in qa_pend_viewer.text

    qa_pend_editor = client.post(
        "/api/search/ask",
        json={"question": "How many snow leopards in draft survey 2025?"},
        headers=editor_headers,
    )
    assert qa_pend_editor.status_code == 200
    assert qa_pend_editor.json()["evidence_status"] == "insufficient_evidence"
    assert qa_pend_editor.json()["sufficiency_reason"] == "only_unapproved_evidence"

    # Private media belonging to Editor must NEVER leak to Viewer
    qa_priv_viewer = client.post(
        "/api/search/ask",
        json={"question": "Where was the Asiatic Wild Dog Dhole pack photographed?"},
        headers=viewer_headers,
    )
    assert qa_priv_viewer.status_code == 200
    assert qa_priv_viewer.json()["sufficient_evidence"] is False
    assert qa_priv_viewer.json()["evidence_status"] == "no_evidence_found"
    assert "Secret Private Den" not in qa_priv_viewer.text

    # Unauthenticated calls fail closed
    assert client.post("/api/search/ask", json={"question": "Nilgiri tahr"}).status_code == 401
    assert client.post("/api/facts/ask", json={"question": "Nilgiri tahr"}).status_code == 401

    # Query audit log recorded safely
    assert db_session.query(ActivityLog).filter(ActivityLog.action == "factual_query").count() >= 4


def test_phase3_4_multiple_sources_and_conflict_detection(
    client, editor_headers, reviewer_headers, viewer_headers
):
    """
    Phase 3 & 4:
    - Multiple complementary approved sources combine into a multi-source supported answer.
    - Conflicting approved sources trigger 'conflicting_evidence' without picking one silently.
    """
    f1 = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Kodagu Corridor Tree Census",
        fact_value="1,240 native fruiting trees planted across Kodagu corridors.",
        category="Programme",
        reporting_period="2024",
        source_document_name="Kodagu Restoration Monograph #4",
        source_drive_file_id="1KodaguTrees04",
        source_url="https://drive.google.com/file/d/1KodaguTrees04/view",
    )
    f2 = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Kodagu Corridor Village Engagement",
        fact_value="38 local schools participated in Kodagu conservation workshops.",
        category="Programme",
        reporting_period="2024",
        source_document_name="Kodagu Community Outreach Brief",
        source_drive_file_id="1KodaguSchools05",
        source_url="https://drive.google.com/file/d/1KodaguSchools05/view",
    )

    multi = client.post(
        "/api/facts/ask",
        json={"question": "What trees and schools were involved in Kodagu corridors?"},
        headers=viewer_headers,
    )
    assert multi.status_code == 200
    mbody = multi.json()
    assert mbody["evidence_status"] == "supported"
    assert mbody["sufficient_evidence"] is True
    source_ids = {s["source_id"] for s in mbody["sources"]}
    assert {f1["id"], f2["id"]}.issubset(source_ids)

    # Conflicting facts on the same metric/topic & period
    c1 = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Bhadra Leopard Count 2024",
        fact_value="94 leopards recorded in Bhadra Reserve.",
        reporting_period="2024",
        source_document_name="Bhadra Field Summary A",
        source_drive_file_id="1BhadraA",
        source_url="https://drive.google.com/file/d/1BhadraA/view",
    )
    c2 = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Bhadra Leopard Count Revised 2024",
        fact_value="132 leopards recorded in Bhadra Reserve.",
        reporting_period="2024",
        source_document_name="Bhadra Field Summary B",
        source_drive_file_id="1BhadraB",
        source_url="https://drive.google.com/file/d/1BhadraB/view",
    )

    conflict_res = client.post(
        "/api/facts/ask",
        json={"question": "What is the leopard count in Bhadra in 2024?"},
        headers=viewer_headers,
    )
    assert conflict_res.status_code == 200
    cbody = conflict_res.json()
    assert cbody["evidence_status"] == "conflicting_evidence"
    assert cbody["sufficient_evidence"] is False
    assert cbody["answer_summary"] == "I do not know."
    assert cbody["fallback_message"] == "I do not know."
    assert cbody["documented_facts"] == []
    assert cbody["sources"] == []
    assert len(cbody["conflicts"]) >= 1
    assert set(cbody["conflicts"][0]["conflicting_fact_ids"]) == {c1["id"], c2["id"]}


def test_phase4_5_dates_missing_links_inaccessible_and_alembic_007(
    client, editor_headers, reviewer_headers, viewer_headers, monkeypatch
):
    """
    Phase 4 & 5:
    - Distinguishes source_published_at vs archive_ingested_at ('Date unavailable' when missing).
    - Missing/invalid links display 'Original source unavailable' and never fabricate URLs.
    - Date-seeking questions fail safely when source_published_at is absent.
    - Inaccessible sources (broken URL or Drive 404 verify_sources=True) return 'source_inaccessible'.
    - Irrelevant / year-mismatched approved facts produce 'insufficient_evidence' (distinct from 'no_evidence_found').
    - Alembic upgrade 006 -> 007 preserves existing facts without copying created_at to source_published_at.
    """
    undated = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Malabar Civet Historical Sighting Report",
        fact_value="2 verified nocturnal sightings logged in lowlands.",
        reporting_period="2023",
        source_document_name="Malabar Lowlands Compendium",
        source_drive_file_id="1MalabarCompendium01",
        source_url="https://drive.google.com/file/d/1MalabarCompendium01/view",
        source_published_at=None,
        source_modified_at=None,
        source_indexed_at=None,
    )
    assert undated["source_published_at"] is None
    assert undated["display_publication_date"] == "Date unavailable"
    assert undated["display_modified_date"] == "Date unavailable"
    assert undated["archive_ingested_at"] is not None

    # Supported non-date query against undated approved document must show 'Date unavailable' without inventing a date
    undated_supported = client.post(
        "/api/facts/ask",
        json={"question": "How many Malabar Civet nocturnal sightings were logged in lowlands?"},
        headers=viewer_headers,
    )
    assert undated_supported.status_code == 200
    us_body = undated_supported.json()
    assert us_body["evidence_status"] == "supported"
    assert us_body["sufficient_evidence"] is True
    assert us_body["sources"][0]["display_publication_date"] == "Date unavailable"
    assert "Publication date: Date unavailable" in us_body["answer_summary"]

    # Date question when publication date is unavailable must NOT substitute archive_ingested_at
    date_qa = client.post(
        "/api/facts/ask",
        json={"question": "When was the Malabar Civet sighting report published?"},
        headers=viewer_headers,
    )
    assert date_qa.status_code == 200
    dbody = date_qa.json()
    assert dbody["evidence_status"] == "insufficient_evidence"
    assert dbody["sufficient_evidence"] is False
    assert dbody["sufficiency_reason"] == "missing_publication_date"
    assert dbody["answer_summary"] == "I do not know."
    assert dbody["fallback_message"] == "I do not know."
    assert dbody["documented_facts"] == []
    assert dbody["sources"] == []
    assert any("Date unavailable" in note for note in dbody["missing_details"])

    # Year-mismatched approved fact -> insufficient_evidence (not supported for wrong year, and distinct from no_evidence_found)
    mismatch_qa = client.post(
        "/api/facts/ask",
        json={"question": "How many Malabar Civet sightings were recorded in 2025?"},
        headers=viewer_headers,
    )
    assert mismatch_qa.status_code == 200
    assert mismatch_qa.json()["evidence_status"] == "insufficient_evidence"
    assert mismatch_qa.json()["sufficiency_reason"] == "partial_or_irrelevant_evidence"
    assert mismatch_qa.json()["answer_summary"] == "I do not know."
    assert mismatch_qa.json()["fallback_message"] == "I do not know."
    assert mismatch_qa.json()["sources"] == []

    # Fact with missing/invalid original source link -> source_inaccessible & 'I do not know.'
    broken_fact = _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Gharial Nesting Reference Missing Link",
        fact_value="18 gharial nests documented on river sandbanks.",
        reporting_period="2024",
        source_document_name="Riverine Audit Annex",
        source_drive_file_id="x",
        source_url="unavailable",
        source_published_at="2024-05-10",
    )
    assert broken_fact["display_url"] == "Original source unavailable"
    broken_qa = client.post(
        "/api/facts/ask",
        json={"question": "How many gharial nests were documented on river sandbanks?"},
        headers=viewer_headers,
    )
    assert broken_qa.status_code == 200
    bbody = broken_qa.json()
    assert bbody["evidence_status"] == "source_inaccessible"
    assert bbody["sufficient_evidence"] is False
    assert bbody["answer_summary"] == "I do not know."
    assert bbody["fallback_message"] == "I do not know."
    assert bbody["documented_facts"] == []
    assert bbody["sources"] == []
    assert len(bbody["missing_details"]) >= 1

    # Live Drive accessibility verification returning 404 also flags source_inaccessible
    _create_and_approve_fact(
        client,
        editor_headers,
        reviewer_headers,
        title="Pangolin Scale Seizure Dataset",
        fact_value="12 seizure case files reviewed across border zones.",
        reporting_period="2024",
        source_document_name="Pangolin Case Dossier",
        source_drive_file_id="1DeletedDriveFactDoc404",
        source_url="https://drive.google.com/file/d/1DeletedDriveFactDoc404/view",
        source_published_at="2024-09-12",
    )
    monkeypatch.setattr(settings, "GOOGLE_DRIVE_API_KEY", "AIzaSyValidPhase4Key1234567890")
    mock_drive = MagicMock()
    mock_drive.files().get().execute.return_value = {
        "id": "1DeletedDriveFactDoc404",
        "name": "Pangolin Case Dossier",
        "trashed": True,
    }
    with patch("googleapiclient.discovery.build", return_value=mock_drive):
        live_inacc = client.post(
            "/api/facts/ask",
            json={"question": "How many pangolin seizure case files were reviewed?", "verify_sources": True},
            headers=viewer_headers,
        )
        assert live_inacc.status_code == 200
        assert live_inacc.json()["evidence_status"] == "source_inaccessible"
        assert live_inacc.json()["answer_summary"] == "I do not know."
        assert live_inacc.json()["fallback_message"] == "I do not know."
        assert live_inacc.json()["sources"] == []

    # Alembic 006 -> 007 upgrade preserves existing facts without fabricating publication dates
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
            command.upgrade(cfg, "006_image_rights_protection")
            eng = create_engine(db_url)
            with eng.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO facts (id, title, fact_value, category, reporting_period, "
                    "source_document_name, source_url, approval_status, created_at, updated_at) "
                    "VALUES ('f-legacy-06', 'Legacy Fact', '99 tigers counted', 'Statistics', '2022', "
                    "'Legacy Report', 'https://drive.google.com/file/d/1Legacy06/view', 'approved', "
                    "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )

            command.upgrade(cfg, "head")
            cols = {c["name"] for c in inspect(eng).get_columns("facts")}
            assert {"source_published_at", "source_modified_at", "source_indexed_at", "supporting_excerpt"}.issubset(cols)
            with eng.connect() as conn:
                row = conn.exec_driver_sql(
                    "SELECT title, source_published_at FROM facts WHERE id='f-legacy-06'"
                ).fetchone()
                assert row[0] == "Legacy Fact"
                assert row[1] is None
        finally:
            settings.DATABASE_URL = orig_url
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)


def test_alembic_version_32_char_limit_reproduction_and_rollback():
    """
    Reproduces PostgreSQL's 32-character alembic_version.version_num rejection on
    '007_fact_source_dates_and_evidence' (34 chars), verifies transactional rollback leaves no partial
    schema changes, and verifies widening allows 007 + future long revisions to apply cleanly.
    """
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    from app.database.migrations import ALEMBIC_VERSION_NUM_LENGTH

    rev_007 = "007_fact_source_dates_and_evidence"
    assert len(rev_007) == 34
    assert ALEMBIC_VERSION_NUM_LENGTH >= 128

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
            command.upgrade(cfg, "006_image_rights_protection")
            eng = create_engine(db_url)

            # Enforce strict <=32 character limit (simulating PostgreSQL VARCHAR(32) on alembic_version)
            with eng.begin() as conn:
                conn.exec_driver_sql(
                    "CREATE TABLE alembic_version_strict ("
                    "version_num VARCHAR(32) NOT NULL CHECK (length(version_num) <= 32), "
                    "CONSTRAINT alembic_version_strict_pkc PRIMARY KEY (version_num))"
                )
                conn.exec_driver_sql(
                    "INSERT INTO alembic_version_strict SELECT version_num FROM alembic_version"
                )
                conn.exec_driver_sql("DROP TABLE alembic_version")
                conn.exec_driver_sql("ALTER TABLE alembic_version_strict RENAME TO alembic_version")

            # Transactional failure: under transactional DDL (as in PostgreSQL),
            # failing to write >32-char revision ID rolls back ALTER TABLE facts completely.
            import sqlite3
            raw_conn = sqlite3.connect(tmp_db.name, isolation_level=None)
            try:
                raw_conn.execute("BEGIN")
                raw_conn.execute("ALTER TABLE facts ADD COLUMN source_published_at VARCHAR(64)")
                try:
                    raw_conn.execute("UPDATE alembic_version SET version_num = ?", (rev_007,))
                    assert False, "Expected length constraint failure for 34-char revision ID"
                except sqlite3.IntegrityError:
                    raw_conn.execute("ROLLBACK")
            finally:
                raw_conn.close()

            # Confirm complete rollback: neither partial facts column nor updated version_num remains
            eng.dispose()
            eng = create_engine(db_url)
            fact_cols_after_fail = {c["name"] for c in inspect(eng).get_columns("facts")}
            assert "source_published_at" not in fact_cols_after_fail
            with eng.connect() as conn:
                current_rev = conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar()
                assert current_rev == "006_image_rights_protection"

            # Verify Alembic command.upgrade itself rejects 34-char rev under strict 32-char check
            try:
                command.upgrade(cfg, "head")
                assert False, "Expected Alembic upgrade to fail under strict 32-char version_num constraint"
            except Exception as exc:
                assert "constraint" in str(exc).lower() or "32" in str(exc).lower() or "integrity" in str(exc).lower()

            # Now simulate widened column (VARCHAR(128)) and verify full Alembic upgrade succeeds
            with eng.begin() as conn:
                conn.exec_driver_sql(
                    f"CREATE TABLE alembic_version_wide ("
                    f"version_num VARCHAR({ALEMBIC_VERSION_NUM_LENGTH}) NOT NULL, "
                    f"CONSTRAINT alembic_version_wide_pkc PRIMARY KEY (version_num))"
                )
                conn.exec_driver_sql(
                    "INSERT INTO alembic_version_wide SELECT version_num FROM alembic_version"
                )
                conn.exec_driver_sql("DROP TABLE alembic_version")
                conn.exec_driver_sql("ALTER TABLE alembic_version_wide RENAME TO alembic_version")

            command.upgrade(cfg, "head")
            with eng.connect() as conn:
                assert conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar() == rev_007
            fact_cols_after_ok = {c["name"] for c in inspect(eng).get_columns("facts")}
            assert {"source_published_at", "source_modified_at", "source_indexed_at", "supporting_excerpt"}.issubset(
                fact_cols_after_ok
            )
        finally:
            settings.DATABASE_URL = orig_url
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)


def test_alembic_postgres_widening_ddl_and_transactional_behavior():
    """
    Verifies ensure_alembic_version_capacity emits exact PostgreSQL ALTER COLUMN TYPE VARCHAR(128)
    when length < 128, creates VARCHAR(128) on fresh DBs, is idempotent when >= 128,
    and confirms Alembic PostgresqlImpl uses transactional_ddl=True.
    """
    import sqlalchemy as sa
    from alembic.ddl.postgresql import PostgresqlImpl
    from app.database.migrations import ALEMBIC_VERSION_NUM_LENGTH, ensure_alembic_version_capacity
    from scripts.verify_and_upgrade_neon import inspect_database_state

    assert PostgresqlImpl.transactional_ddl is True

    # 1. Existing PostgreSQL alembic_version with VARCHAR(32) -> widens to VARCHAR(128)
    executed_sql: list[str] = []
    mock_conn = MagicMock()
    mock_conn.dialect.name = "postgresql"
    mock_conn.execute.side_effect = lambda stmt: executed_sql.append(str(stmt))
    mock_insp = MagicMock()
    mock_insp.get_table_names.return_value = ["users", "facts", "alembic_version"]
    mock_insp.get_columns.return_value = [{"name": "version_num", "type": sa.String(length=32)}]

    with patch("sqlalchemy.inspect", return_value=mock_insp):
        changed = ensure_alembic_version_capacity(mock_conn)
    assert changed is True
    assert executed_sql == [f"ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR({ALEMBIC_VERSION_NUM_LENGTH})"]

    # 2. Already widened VARCHAR(128) -> idempotent no-op
    executed_sql_noop: list[str] = []
    mock_conn.execute.side_effect = lambda stmt: executed_sql_noop.append(str(stmt))
    mock_insp.get_columns.return_value = [{"name": "version_num", "type": sa.String(length=128)}]
    with patch("sqlalchemy.inspect", return_value=mock_insp):
        changed_again = ensure_alembic_version_capacity(mock_conn)
    assert changed_again is False
    assert executed_sql_noop == []

    # 3. Fresh PostgreSQL DB without alembic_version -> creates VARCHAR(128)
    executed_sql_fresh: list[str] = []
    mock_conn.execute.side_effect = lambda stmt: executed_sql_fresh.append(str(stmt))
    mock_insp.get_table_names.return_value = []
    with patch("sqlalchemy.inspect", return_value=mock_insp):
        created = ensure_alembic_version_capacity(mock_conn)
    assert created is True
    assert f"version_num VARCHAR({ALEMBIC_VERSION_NUM_LENGTH})" in executed_sql_fresh[0]

    # 4. Dry-run inspector reports version_num length accurately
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
            command.upgrade(cfg, "head")
            state = inspect_database_state(db_url)
            assert state["current_revision"] == "007_fact_source_dates_and_evidence"
            assert state["alembic_version_num_length"] == ALEMBIC_VERSION_NUM_LENGTH
        finally:
            settings.DATABASE_URL = orig_url
            if old_env is not None:
                os.environ["DATABASE_URL"] = old_env
            else:
                os.environ.pop("DATABASE_URL", None)
