#!/usr/bin/env python3
"""
Safe, non-destructive Alembic pre-flight, JSON backup, and upgrade runner for
CWS SMART ARCHIVE (Phase 1 revision 005 + Phase 2 revision 006).

Safety rules:
- Never modifies or upgrades backend/cws_archive.db.
- Creates a verified JSON snapshot backup of core tables before upgrading.
- Supports --dry-run to inspect current revision, missing columns/indexes, and row counts.
- Preserves all existing records and never promotes unknown/known rights to cleared.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.core.config import settings
from app.database.session import create_db_engine, normalize_database_url

TARGET_HEAD_REVISION = "007_fact_source_dates_and_evidence"
BACKUP_TABLES = (
    "users",
    "drive_connections",
    "media",
    "media_tags",
    "facts",
    "fact_versions",
    "activity_logs",
    "sync_logs",
    "alembic_version",
)
PHASE1_COLUMNS = ("source_provider", "parent_folder_id")
PHASE2_COLUMNS = (
    "copyright_holder",
    "usage_restrictions",
    "rights_source",
    "rights_notes",
    "rights_verified_by",
    "rights_verified_by_id",
    "rights_verified_at",
    "external_use_status",
    "external_use_approved_by",
    "external_use_approved_at",
)
EXPECTED_INDEXES = ("ix_media_parent_folder_id", "ix_media_external_use_status")
PHASE4_FACT_COLUMNS = (
    "source_published_at",
    "source_modified_at",
    "source_indexed_at",
    "supporting_excerpt",
)


def _json_default(value: Any) -> str:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _is_local_primary_sqlite(normalized_url: str) -> bool:
    clean = normalized_url.replace("\\", "/").lower()
    return clean.startswith("sqlite:") and clean.endswith("/backend/cws_archive.db")


def inspect_database_state(database_url: str) -> Dict[str, Any]:
    normalized = normalize_database_url(database_url)
    engine = create_db_engine(normalized)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    current_revision: Optional[str] = None
    row_counts: Dict[str, int] = {}
    media_cols: List[str] = []
    media_indexes: List[str] = []
    activity_cols: List[str] = []

    with engine.connect() as conn:
        for table in BACKUP_TABLES:
            if table in tables:
                row_counts[table] = int(conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar() or 0)
        if "alembic_version" in tables:
            row = conn.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).fetchone()
            current_revision = row[0] if row else None

    if "media" in tables:
        media_cols = [c["name"] for c in inspector.get_columns("media")]
        media_indexes = [i["name"] for i in inspector.get_indexes("media")]
    if "activity_logs" in tables:
        activity_cols = [c["name"] for c in inspector.get_columns("activity_logs")]
    fact_cols: List[str] = []
    if "facts" in tables:
        fact_cols = [c["name"] for c in inspector.get_columns("facts")]
    version_num_length: Optional[int] = None
    if "alembic_version" in tables:
        av_cols = {c["name"]: c for c in inspector.get_columns("alembic_version")}
        vcol = av_cols.get("version_num")
        version_num_length = getattr(vcol.get("type"), "length", None) if vcol else None

    engine.dispose()
    return {
        "dialect": engine.dialect.name,
        "tables": sorted(tables),
        "current_revision": current_revision,
        "alembic_version_num_length": version_num_length,
        "version_column_widening_needed": bool(
            engine.dialect.name in ("postgresql", "postgres")
            and version_num_length is not None
            and version_num_length < 128
        ),
        "row_counts": row_counts,
        "missing_phase1_columns": [c for c in PHASE1_COLUMNS if c not in media_cols],
        "missing_phase2_media_columns": [c for c in PHASE2_COLUMNS if c not in media_cols],
        "missing_phase4_fact_columns": [c for c in PHASE4_FACT_COLUMNS if c not in fact_cols],
        "missing_audit_metadata": "audit_metadata" not in activity_cols if "activity_logs" in tables else True,
        "missing_phase1_phase2_indexes": [idx for idx in EXPECTED_INDEXES if idx not in media_indexes],
    }


def export_verified_backup(database_url: str, output_path: Path) -> Dict[str, Any]:
    normalized = normalize_database_url(database_url)
    engine = create_db_engine(normalized)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    snapshot: Dict[str, Any] = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "dialect": engine.dialect.name,
        "tables": {},
    }
    row_counts: Dict[str, int] = {}

    with engine.connect() as conn:
        for table in BACKUP_TABLES:
            if table not in tables:
                continue
            rows = conn.execute(text(f"SELECT * FROM {table}")).mappings().all()
            serializable = [dict(r) for r in rows]
            snapshot["tables"][table] = serializable
            row_counts[table] = len(serializable)

    engine.dispose()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(snapshot, default=_json_default, indent=2), encoding="utf-8")

    # Read back to verify JSON backup integrity and row count match
    verified = json.loads(output_path.read_text(encoding="utf-8"))
    for table, count in row_counts.items():
        if len(verified.get("tables", {}).get(table, [])) != count:
            raise RuntimeError(f"Backup verification mismatch on table '{table}'.")

    return {"backup_path": str(output_path), "row_counts": row_counts}


def run_safe_upgrade(
    database_url: str,
    *,
    dry_run: bool = False,
    backup_path: Optional[Path] = None,
) -> Dict[str, Any]:
    normalized = normalize_database_url(database_url)
    if _is_local_primary_sqlite(normalized):
        raise ValueError("Refusing to run migration against local backend/cws_archive.db.")

    before = inspect_database_state(normalized)
    if dry_run:
        return {"success": True, "dry_run": True, "before": before}

    if "users" not in before["tables"] or "media" not in before["tables"]:
        raise RuntimeError("Target database is missing core CWS Archive tables ('users'/'media'). Aborting.")

    if backup_path is None:
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        resolved_backup_path = Path(BASE_DIR) / f"neon_backup_{ts}.json"
    else:
        resolved_backup_path = Path(backup_path)
    backup_result = export_verified_backup(normalized, resolved_backup_path)

    alembic_ini = os.path.join(BASE_DIR, "alembic.ini")
    cfg = Config(alembic_ini)
    cfg.set_main_option("script_location", os.path.join(BASE_DIR, "alembic"))

    orig_env_url = os.environ.get("DATABASE_URL")
    orig_settings_url = settings.DATABASE_URL
    os.environ["DATABASE_URL"] = normalized
    settings.DATABASE_URL = normalized
    try:
        # If bootstrapped before Alembic tracking existed, anchor at 004 before upgrading to 006
        if before["current_revision"] is None and "alembic_version" not in before["tables"]:
            command.stamp(cfg, "004_firebase_auth_user_fields")
        command.upgrade(cfg, TARGET_HEAD_REVISION)
    finally:
        settings.DATABASE_URL = orig_settings_url
        if orig_env_url is not None:
            os.environ["DATABASE_URL"] = orig_env_url
        else:
            os.environ.pop("DATABASE_URL", None)

    after = inspect_database_state(normalized)
    for table, count in before["row_counts"].items():
        if table == "alembic_version":
            continue
        if after["row_counts"].get(table) != count:
            raise RuntimeError(
                f"Post-migration row count mismatch on '{table}': before={count}, after={after['row_counts'].get(table)}"
            )

    if after["current_revision"] != TARGET_HEAD_REVISION:
        raise RuntimeError(f"Expected revision {TARGET_HEAD_REVISION}, got {after['current_revision']}")
    if (
        after["missing_phase1_columns"]
        or after["missing_phase2_media_columns"]
        or after["missing_phase4_fact_columns"]
        or after["missing_phase1_phase2_indexes"]
    ):
        raise RuntimeError(f"Missing expected schema elements after upgrade: {after}")

    return {
        "success": True,
        "dry_run": False,
        "backup": backup_result,
        "before": before,
        "after": after,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe Neon PostgreSQL Alembic 005/006 upgrade helper")
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL") or settings.DATABASE_URL)
    parser.add_argument("--dry-run", action="store_true", help="Inspect schema and revision without modifying DB")
    parser.add_argument("--backup-path", default=None, help="Explicit JSON backup output file path")
    args = parser.parse_args()

    result = run_safe_upgrade(
        args.database_url,
        dry_run=args.dry_run,
        backup_path=Path(args.backup_path) if args.backup_path else None,
    )
    print(json.dumps(result, indent=2, default=_json_default))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
