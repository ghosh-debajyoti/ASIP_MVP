#!/usr/bin/env python3
"""
CWS SMART ARCHIVE — Safe, Repeatable SQLite to PostgreSQL (Neon) Migration Script

Features:
- Completely preserves the original source SQLite database (opened read-only).
- Creates and validates an integrity-checked timestamped backup before any operation.
- Safe, idempotent, and non-destructive: skips already-migrated records based on Primary Keys.
- Respects foreign-key dependency order across all active CWS archive tables.
- Handles PostgreSQL dialect differences (JSON serialization, DateTime timezones, Booleans).
- Validates post-migration row counts and verifies the administrator account (usr-debajyoti).
- Supports --dry-run for zero-risk planning.

Rollback and Recovery Instructions:
1. Source SQLite Database:
   The source SQLite database (backend/cws_archive.db) is accessed strictly in read-only
   mode. It is never altered, truncated, or dropped by this script.
2. Verified Backup:
   A verified backup copy is created at:
     backend/cws_archive_backup_<timestamp>.db
   To restore from this backup locally if needed:
     cp backend/cws_archive_backup_<timestamp>.db backend/cws_archive.db
3. Target PostgreSQL Database:
   If a migration run needs to be rolled back or restarted cleanly on the target database:
     TRUNCATE TABLE media_tags, fact_versions, media, drive_connections,
                    activity_logs, sync_logs, facts, users CASCADE;
   Then re-run this migration script.
"""

import argparse
import hashlib
import json
import logging
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Integer,
    JSON,
    MetaData,
    String,
    Table,
    Text,
    inspect,
    select,
    text,
)
from sqlalchemy.orm import Session

# Ensure backend root is on sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.core.config import settings
from app.database.base import Base
from app.database.migrations import run_schema_migrations
from app.database.session import create_db_engine, normalize_database_url
import app.models  # Register all SQLAlchemy models

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("cws.migration")

# Strict foreign-key dependency order across all 19 SQLite tables
MIGRATION_TABLES = [
    "users",
    "categories",
    "drive_connections",
    "storage_connections",
    "media",
    "media_tags",
    "image_classifications",
    "image_embeddings",
    "image_tags",
    "image_categories",
    "cloud_files",
    "sync_jobs",
    "processing_jobs",
    "favourites",
    "facts",
    "fact_versions",
    "activity_logs",
    "sync_logs",
    "alembic_version",
]


def _map_sqlite_type(col_type: str):
    """Maps SQLite column type declarations to portable SQLAlchemy types."""
    t = (col_type or "").upper().strip()
    if "BIGINT" in t:
        return BigInteger
    if "INT" in t:
        return Integer
    if "FLOAT" in t or "REAL" in t or "DOUBLE" in t or "NUMERIC" in t:
        return Float
    if "BOOL" in t:
        return Boolean
    if "JSON" in t:
        return JSON
    if "DATETIME" in t or "TIMESTAMP" in t:
        return DateTime(timezone=True)
    if "TEXT" in t:
        return Text
    if "VARCHAR" in t or "CHAR" in t:
        import re
        m = re.search(r"\((\d+)\)", t)
        return String(int(m.group(1))) if m else String(255)
    return Text


def build_extra_tables_metadata(sqlite_conn: sqlite3.Connection, table_names: List[str]) -> MetaData:
    """
    Reflects SQLite tables not defined in app.models into a portable SQLAlchemy MetaData
    so they can be created and migrated cleanly in PostgreSQL with FKs intact.
    """
    extra_meta = MetaData()
    cursor = sqlite_conn.cursor()

    # Register referenced parent tables lightly if needed for ForeignKey resolution
    for t_name in table_names:
        cols_info = cursor.execute(f'PRAGMA table_info("{t_name}")').fetchall()
        fks_info = cursor.execute(f'PRAGMA foreign_key_list("{t_name}")').fetchall()
        fk_map: Dict[str, str] = {}
        for fk in fks_info:
            # fk: (id, seq, table, from, to, on_update, on_delete, match)
            fk_map[fk[3]] = f"{fk[2]}.{fk[4]}"

        sa_cols = []
        for col in cols_info:
            # col: (cid, name, type, notnull, dflt_value, pk)
            col_name = col[1]
            col_type = _map_sqlite_type(col[2])
            is_pk = bool(col[5])
            nullable = not bool(col[3]) and not is_pk
            args = [col_name, col_type]
            if col_name in fk_map and fk_map[col_name].split(".")[0] in table_names:
                args.append(ForeignKey(fk_map[col_name]))
            sa_cols.append(Column(*args, primary_key=is_pk, nullable=nullable))

        Table(t_name, extra_meta, *sa_cols)

    return extra_meta


def compute_sha256(file_path: str) -> str:
    """Computes SHA-256 checksum of a file."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def create_verified_backup(source_path: str) -> str:
    """
    Creates a timestamped backup of the SQLite database and verifies its integrity.
    Returns the absolute path to the verified backup file.
    """
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Source SQLite database not found at: {source_path}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"cws_archive_backup_{timestamp}.db"
    backup_path = os.path.join(os.path.dirname(source_path), backup_filename)

    logger.info("Creating backup of %s -> %s", source_path, backup_path)
    shutil.copy2(source_path, backup_path)

    # Verify backup existence and size
    if not os.path.exists(backup_path):
        raise RuntimeError(f"Backup creation failed: file does not exist at {backup_path}")

    size_bytes = os.path.getsize(backup_path)
    if size_bytes == 0:
        raise RuntimeError(f"Backup file is empty (0 bytes): {backup_path}")

    # Verify SQLite internal integrity
    conn = sqlite3.connect(backup_path)
    try:
        cursor = conn.cursor()
        integrity_result = cursor.execute("PRAGMA integrity_check").fetchone()
        if not integrity_result or integrity_result[0] != "ok":
            raise RuntimeError(f"Backup failed SQLite integrity check: {integrity_result}")
    finally:
        conn.close()

    checksum = compute_sha256(backup_path)
    logger.info(
        "Backup verified successfully: %s (%d bytes, sha256=%s...)",
        backup_filename,
        size_bytes,
        checksum[:16],
    )
    return backup_path


def get_source_sqlite_tables(sqlite_conn: sqlite3.Connection) -> Set[str]:
    """Returns the set of existing tables in the source SQLite database."""
    cursor = sqlite_conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    return {row[0] for row in cursor.fetchall()}


def get_source_row_count(sqlite_conn: sqlite3.Connection, table_name: str) -> int:
    """Returns the row count for a table in the source SQLite database."""
    cursor = sqlite_conn.cursor()
    cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    return cursor.fetchone()[0]


def parse_datetime(val: Any) -> Optional[datetime]:
    """Safely parses SQLite string or timestamp into a timezone-aware UTC datetime."""
    if val is None:
        return None
    if isinstance(val, datetime):
        if val.tzinfo is None:
            return val.replace(tzinfo=timezone.utc)
        return val

    val_str = str(val).strip()
    # Normalize ISO format with trailing Z
    if val_str.endswith("Z"):
        val_str = val_str[:-1] + "+00:00"

    formats = [
        "%Y-%m-%d %H:%M:%S.%f%z",
        "%Y-%m-%d %H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(val_str, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue

    try:
        dt = datetime.fromisoformat(val_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        logger.warning("Could not parse datetime string: %s", val_str)
        return None


def adapt_row_for_target(row_dict: Dict[str, Any], target_table: Table) -> Dict[str, Any]:
    """
    Adapts SQLite column values to match target SQLAlchemy / PostgreSQL column types.
    Handles JSON deserialization, Datetime parsing, and Boolean conversions.
    """
    adapted: Dict[str, Any] = {}
    target_cols = {c.name: c for c in target_table.columns}

    for col_name, val in row_dict.items():
        if col_name not in target_cols:
            continue

        target_col = target_cols[col_name]
        col_type_str = str(target_col.type).upper()

        if val is None:
            if not target_col.nullable:
                if target_col.default is not None and hasattr(target_col.default, "arg"):
                    val = target_col.default.arg if not callable(target_col.default.arg) else target_col.default.arg(None)
                elif "BOOLEAN" in col_type_str:
                    val = False
                elif "JSON" in col_type_str:
                    val = [] if ("categories" in col_name or "keywords" in col_name) else {}
                else:
                    adapted[col_name] = None
                    continue
            else:
                adapted[col_name] = None
                continue

        if "BOOLEAN" in col_type_str:
            if isinstance(val, bool):
                adapted[col_name] = val
            elif isinstance(val, (int, float)):
                adapted[col_name] = bool(val)
            elif isinstance(val, str):
                adapted[col_name] = val.strip().lower() in ("1", "true", "t", "yes")
            else:
                adapted[col_name] = bool(val)

        elif "JSON" in col_type_str:
            if isinstance(val, (dict, list)):
                adapted[col_name] = val
            elif isinstance(val, str):
                trimmed = val.strip()
                if not trimmed:
                    adapted[col_name] = [] if "categories" in col_name or "keywords" in col_name else {}
                else:
                    try:
                        adapted[col_name] = json.loads(trimmed)
                    except Exception:
                        logger.warning("Failed to parse JSON for %s: %s", col_name, trimmed[:60])
                        adapted[col_name] = [] if trimmed.startswith("[") else {}
            else:
                adapted[col_name] = val

        elif "DATETIME" in col_type_str or "TIMESTAMP" in col_type_str:
            adapted[col_name] = parse_datetime(val)

        elif "INT" in col_type_str:
            try:
                adapted[col_name] = int(val)
            except (ValueError, TypeError):
                adapted[col_name] = val

        elif "FLOAT" in col_type_str or "NUMERIC" in col_type_str:
            try:
                adapted[col_name] = float(val)
            except (ValueError, TypeError):
                adapted[col_name] = val

        else:
            adapted[col_name] = val

    return adapted


def migrate_database(
    source_sqlite_path: str,
    target_url: str,
    dry_run: bool = False,
    batch_size: int = 100,
    skip_backup: bool = False,
) -> Dict[str, Any]:
    """
    Executes the migration from SQLite to PostgreSQL (or target engine).
    Returns a dictionary summarizing results and row counts per table.
    """
    normalized_target_url = normalize_database_url(target_url)

    if not os.path.isabs(source_sqlite_path):
        source_sqlite_path = os.path.abspath(source_sqlite_path)

    if not os.path.exists(source_sqlite_path):
        raise FileNotFoundError(f"Source SQLite file does not exist: {source_sqlite_path}")

    # 1. Verified Backup
    backup_path = None
    if not skip_backup and not dry_run:
        backup_path = create_verified_backup(source_sqlite_path)
    elif dry_run:
        logger.info("[DRY RUN] Skipping backup creation.")

    # 2. Connect to Source SQLite in read-only mode
    sqlite_uri = f"file:{source_sqlite_path}?mode=ro"
    sqlite_conn = sqlite3.connect(sqlite_uri, uri=True)
    sqlite_conn.row_factory = sqlite3.Row

    # 3. Connect to Target Engine (never log credentials)
    logger.info("Connecting to target database...")
    target_engine = create_db_engine(normalized_target_url)

    source_tables = get_source_sqlite_tables(sqlite_conn)
    extra_table_names = [
        t for t in MIGRATION_TABLES
        if t in source_tables and t not in Base.metadata.tables and t != "alembic_version"
    ]
    extra_meta = build_extra_tables_metadata(sqlite_conn, extra_table_names) if extra_table_names else MetaData()

    # 4. Initialize target schema (only in live mode; dry-run is strictly read-only)
    if not dry_run:
        logger.info("Ensuring target schema tables and migrations exist...")
        Base.metadata.create_all(bind=target_engine)
        run_schema_migrations(target_engine)
        if extra_table_names:
            extra_meta.create_all(bind=target_engine)

        # Ensure alembic_version table exists on target with sufficient width (>32 chars)
        with target_engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS alembic_version ("
                    "version_num VARCHAR(128) NOT NULL, "
                    "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"
                )
            )

    target_tables = set(inspect(target_engine).get_table_names())
    logger.info("Found %d tables in source SQLite: %s", len(source_tables), sorted(source_tables))
    logger.info("Found %d tables in target database: %s", len(target_tables), sorted(target_tables))

    table_results: List[Dict[str, Any]] = []

    # 5. Migrate or compare each table in dependency order
    for table_name in MIGRATION_TABLES:
        if table_name not in source_tables:
            logger.info("Table '%s' not present in source SQLite. Skipping.", table_name)
            continue

        src_count = get_source_row_count(sqlite_conn, table_name)
        table_exists_in_target = table_name in target_tables

        if src_count == 0:
            actual_target_count = 0
            if table_exists_in_target:
                with target_engine.connect() as conn:
                    res = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).fetchone()
                    actual_target_count = res[0] if res else 0
            status_str = "NO_SCHEMA" if not table_exists_in_target else ("EMPTY" if actual_target_count == 0 else "DIFF")
            logger.info("Table '%s' is empty in source (0 rows, %d target rows) [%s].", table_name, actual_target_count, status_str)
            table_results.append({
                "table": table_name,
                "source_rows": 0,
                "target_rows": actual_target_count,
                "inserted": 0,
                "would_insert": 0,
                "skipped": 0,
                "status": status_str,
            })
            continue

        # Fetch all rows from source SQLite
        cursor = sqlite_conn.cursor()
        cursor.execute(f'SELECT * FROM "{table_name}"')
        source_rows = [dict(row) for row in cursor.fetchall()]

        # Resolve target table object
        target_table: Optional[Table] = None
        if table_name in Base.metadata.tables:
            target_table = Base.metadata.tables[table_name]
        elif table_name in extra_meta.tables:
            target_table = extra_meta.tables[table_name]
        elif table_name == "alembic_version":
            target_table = Table(
                "alembic_version",
                Base.metadata,
                Column("version_num", String(128), primary_key=True),
                extend_existing=True,
            )

        if target_table is None:
            logger.warning("Target table metadata for '%s' not found. Skipping.", table_name)
            continue

        pk_cols = [c.name for c in target_table.primary_key.columns]
        primary_key_col = pk_cols[0] if pk_cols else "id"

        # Query existing primary keys on target to enforce idempotency and accurate dry-run comparison
        existing_pks: Set[Any] = set()
        if table_exists_in_target:
            with target_engine.connect() as conn:
                try:
                    res = conn.execute(text(f'SELECT "{primary_key_col}" FROM "{table_name}"')).fetchall()
                    existing_pks = {row[0] for row in res}
                except Exception as e:
                    logger.warning("Could not query existing PKs for '%s': %s", table_name, e)

        rows_to_insert = []
        skipped_count = 0

        for row in source_rows:
            pk_val = row.get(primary_key_col)
            if pk_val in existing_pks:
                skipped_count += 1
                continue

            adapted = adapt_row_for_target(row, target_table)
            rows_to_insert.append(adapted)

        inserted_count = 0
        if not dry_run and rows_to_insert:
            with target_engine.begin() as conn:
                for i in range(0, len(rows_to_insert), batch_size):
                    batch = rows_to_insert[i : i + batch_size]
                    conn.execute(target_table.insert(), batch)
            inserted_count = len(rows_to_insert)

        # Query actual target row count (in both live and dry-run modes)
        target_count = 0
        if table_exists_in_target:
            with target_engine.connect() as conn:
                res = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).fetchone()
                target_count = res[0] if res else 0

        if dry_run:
            if not table_exists_in_target:
                status_str = "NO_SCHEMA"
            elif target_count == src_count and len(rows_to_insert) == 0:
                status_str = "MATCH"
            elif target_count == 0:
                status_str = "EMPTY_TARGET"
            else:
                status_str = "DIFF"
        else:
            status_str = "MATCH" if target_count >= src_count else "MISMATCH"

        table_results.append({
            "table": table_name,
            "source_rows": src_count,
            "target_rows": target_count,
            "inserted": inserted_count,
            "would_insert": len(rows_to_insert),
            "skipped": skipped_count,
            "status": status_str,
        })

        logger.info(
            "Table '%s': %d source -> %d target (%s: %d, skipped: %d) [%s]",
            table_name,
            src_count,
            target_count,
            "would_insert" if dry_run else "inserted",
            len(rows_to_insert) if dry_run else inserted_count,
            skipped_count,
            status_str,
        )

    # 6. Specific validation for admin user (usr-debajyoti)
    admin_verified = False
    admin_details: Dict[str, Any] = {}
    if "users" in target_tables or not dry_run:
        with target_engine.connect() as conn:
            admin_row = conn.execute(
                text("SELECT id, email, role, firebase_uid, is_active FROM users WHERE email='debajyoti0607@gmail.com'")
            ).fetchone()
            if admin_row:
                admin_verified = True
                admin_details = {
                    "id": admin_row[0],
                    "email": admin_row[1],
                    "role": admin_row[2],
                    "firebase_uid": admin_row[3],
                    "is_active": bool(admin_row[4]),
                }

    sqlite_conn.close()

    return {
        "success": all(r["status"] in ("MATCH", "EMPTY") for r in table_results) if not dry_run else True,
        "dry_run": dry_run,
        "backup_path": backup_path,
        "table_results": table_results,
        "admin_verified": admin_verified,
        "admin_details": admin_details,
    }


def print_summary(summary: Dict[str, Any]) -> None:
    """Prints a structured summary of the migration."""
    is_dry = summary["dry_run"]
    action_col = "Would Insert" if is_dry else "Inserted"
    print("\n" + "=" * 92)
    print(" CWS SMART ARCHIVE — DATABASE MIGRATION SUMMARY")
    print("=" * 92)
    print(f" Mode:        {'DRY-RUN (Read-Only Target Check)' if is_dry else 'LIVE MIGRATION'}")
    if summary.get("backup_path"):
        print(f" Backup:      {summary['backup_path']}")
    print("-" * 92)
    print(f"{'Table Name':<20} | {'Source':<8} | {'Target':<8} | {action_col:<12} | {'Skipped':<8} | {'Status':<12}")
    print("-" * 92)
    for r in summary["table_results"]:
        act_val = r.get("would_insert", 0) if is_dry else r.get("inserted", 0)
        print(
            f"{r['table']:<20} | {r['source_rows']:<8} | {r['target_rows']:<8} | "
            f"{act_val:<12} | {r['skipped']:<8} | {r['status']:<12}"
        )
    print("-" * 92)

    if summary.get("admin_verified"):
        ad = summary["admin_details"]
        print(f" Verified Admin Account:")
        print(f"   ID:           {ad.get('id')}")
        print(f"   Email:        {ad.get('email')}")
        print(f"   Role:         {ad.get('role')} (Admin)")
        print(f"   Firebase UID: {ad.get('firebase_uid')}")
        print(f"   Is Active:    {ad.get('is_active')}")
    elif not summary["dry_run"]:
        print(" [WARNING] Admin account debajyoti0607@gmail.com was not located in target database!")

    print("=" * 76 + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Safe, repeatable SQLite to PostgreSQL (Neon) migration script for CWS SMART ARCHIVE."
    )
    parser.add_argument(
        "--source",
        default=os.path.join(BASE_DIR, "cws_archive.db"),
        help="Path to source SQLite database file (default: backend/cws_archive.db)",
    )
    parser.add_argument(
        "--target-url",
        default=os.getenv("TARGET_DATABASE_URL") or os.getenv("DATABASE_URL"),
        help="Target PostgreSQL connection URL. Can also be set via TARGET_DATABASE_URL or DATABASE_URL env var.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect source records and simulate schema creation without writing changes to target.",
    )
    parser.add_argument(
        "--skip-backup",
        action="store_true",
        help="Skip creating a verified SQLite backup before migration (not recommended for production).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of rows per insert transaction batch (default: 100).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.target_url:
        logger.error(
            "Target database URL is required. Provide --target-url or set TARGET_DATABASE_URL / DATABASE_URL in your environment."
        )
        return 1

    try:
        summary = migrate_database(
            source_sqlite_path=args.source,
            target_url=args.target_url,
            dry_run=args.dry_run,
            batch_size=args.batch_size,
            skip_backup=args.skip_backup,
        )
        print_summary(summary)
        return 0 if summary["success"] else 1
    except Exception as e:
        logger.exception("Migration execution failed: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
