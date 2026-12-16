import logging
import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

logger = logging.getLogger(__name__)

ALEMBIC_VERSION_NUM_LENGTH = 128


def ensure_alembic_version_capacity(connection: Connection) -> bool:
    """
    Ensures alembic_version exists and its version_num column can store revision IDs
    longer than Alembic's 32-character default (e.g. 007_fact_source_dates_and_evidence).
    Returns True if a table creation or column widening DDL statement was executed.
    """
    inspector = sa.inspect(connection)
    tables = set(inspector.get_table_names())
    if "alembic_version" not in tables:
        connection.execute(
            sa.text(
                f"CREATE TABLE IF NOT EXISTS alembic_version ("
                f"version_num VARCHAR({ALEMBIC_VERSION_NUM_LENGTH}) NOT NULL, "
                f"CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)"
                f")"
            )
        )
        return True

    cols = {col["name"]: col for col in inspector.get_columns("alembic_version")}
    version_col = cols.get("version_num")
    current_length = getattr(version_col.get("type"), "length", None) if version_col else None
    dialect_name = (getattr(connection.dialect, "name", "") or "").lower()

    if (
        dialect_name in ("postgresql", "postgres")
        and current_length is not None
        and current_length < ALEMBIC_VERSION_NUM_LENGTH
    ):
        connection.execute(
            sa.text(
                f"ALTER TABLE alembic_version "
                f"ALTER COLUMN version_num TYPE VARCHAR({ALEMBIC_VERSION_NUM_LENGTH})"
            )
        )
        return True

    return False


def run_schema_migrations(engine: Engine):
    """
    Safely ensures any newly added columns exist on existing database tables
    across both SQLite and PostgreSQL.
    """
    dialect = engine.dialect.name
    with engine.connect() as conn:
        try:
            if dialect == "sqlite":
                # Inspect users table
                res = conn.exec_driver_sql("PRAGMA table_info(users)").fetchall()
                user_cols = {row[1] for row in res}
                if user_cols:
                    if "organisation" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN organisation VARCHAR(255) DEFAULT 'Centre for Wildlife Studies (CWS)'")
                    if "hashed_password" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN hashed_password VARCHAR(255)")
                    if "activation_token" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN activation_token VARCHAR(255)")
                    if "activation_token_expires" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN activation_token_expires TIMESTAMP")
                    if "is_activated" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN is_activated BOOLEAN DEFAULT 1")
                    if "firebase_uid" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN firebase_uid VARCHAR(128)")
                    if "email_verified" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN email_verified BOOLEAN DEFAULT 0")
                    if "last_login" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN last_login TIMESTAMP")

                # Inspect media table
                res_media = conn.exec_driver_sql("PRAGMA table_info(media)").fetchall()
                media_cols = {row[1] for row in res_media}
                if media_cols:
                    if "owner_user_id" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN owner_user_id VARCHAR(64)")
                    if "drive_connection_id" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN drive_connection_id VARCHAR(64)")
                    if "is_shared" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN is_shared BOOLEAN DEFAULT 0")
                    if "source_provider" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN source_provider VARCHAR(64) DEFAULT 'google_drive'")
                    if "parent_folder_id" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN parent_folder_id VARCHAR(255)")
                    if "copyright_holder" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN copyright_holder VARCHAR(255)")
                    if "usage_restrictions" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN usage_restrictions TEXT")
                    if "rights_source" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN rights_source VARCHAR(512)")
                    if "rights_notes" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN rights_notes TEXT")
                    if "rights_verified_by" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN rights_verified_by VARCHAR(255)")
                    if "rights_verified_by_id" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN rights_verified_by_id VARCHAR(64)")
                    if "rights_verified_at" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN rights_verified_at TIMESTAMP")
                    if "external_use_status" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN external_use_status VARCHAR(32) DEFAULT 'not_approved'")
                    if "external_use_approved_by" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN external_use_approved_by VARCHAR(255)")
                    if "external_use_approved_at" not in media_cols:
                        conn.exec_driver_sql("ALTER TABLE media ADD COLUMN external_use_approved_at TIMESTAMP")
                    conn.exec_driver_sql(
                        "CREATE INDEX IF NOT EXISTS ix_media_parent_folder_id ON media (parent_folder_id)"
                    )
                    conn.exec_driver_sql(
                        "CREATE INDEX IF NOT EXISTS ix_media_external_use_status ON media (external_use_status)"
                    )

                res_act = conn.exec_driver_sql("PRAGMA table_info(activity_logs)").fetchall()
                act_cols = {row[1] for row in res_act}
                if act_cols and "audit_metadata" not in act_cols:
                    conn.exec_driver_sql("ALTER TABLE activity_logs ADD COLUMN audit_metadata JSON")

                res_facts = conn.exec_driver_sql("PRAGMA table_info(facts)").fetchall()
                fact_cols = {row[1] for row in res_facts}
                if fact_cols:
                    if "source_published_at" not in fact_cols:
                        conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN source_published_at VARCHAR(64)")
                    if "source_modified_at" not in fact_cols:
                        conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN source_modified_at TIMESTAMP")
                    if "source_indexed_at" not in fact_cols:
                        conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN source_indexed_at TIMESTAMP")
                    if "supporting_excerpt" not in fact_cols:
                        conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN supporting_excerpt TEXT")

                conn.commit()

            elif dialect in ("postgresql", "postgres"):
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS organisation VARCHAR(255) DEFAULT 'Centre for Wildlife Studies (CWS)'")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS hashed_password VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS activation_token VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS activation_token_expires TIMESTAMP WITH TIME ZONE")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_activated BOOLEAN DEFAULT TRUE")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS firebase_uid VARCHAR(128)")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN DEFAULT FALSE")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP WITH TIME ZONE")

                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS owner_user_id VARCHAR(64)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS drive_connection_id VARCHAR(64)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS is_shared BOOLEAN DEFAULT FALSE")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS source_provider VARCHAR(64) DEFAULT 'google_drive'")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS parent_folder_id VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS copyright_holder VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS usage_restrictions TEXT")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS rights_source VARCHAR(512)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS rights_notes TEXT")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS rights_verified_by VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS rights_verified_by_id VARCHAR(64)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS rights_verified_at TIMESTAMP WITH TIME ZONE")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS external_use_status VARCHAR(32) DEFAULT 'not_approved'")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS external_use_approved_by VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS external_use_approved_at TIMESTAMP WITH TIME ZONE")
                conn.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_media_parent_folder_id ON media (parent_folder_id)")
                conn.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_media_external_use_status ON media (external_use_status)")
                conn.exec_driver_sql("ALTER TABLE activity_logs ADD COLUMN IF NOT EXISTS audit_metadata JSONB")
                conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN IF NOT EXISTS source_published_at VARCHAR(64)")
                conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN IF NOT EXISTS source_modified_at TIMESTAMP WITH TIME ZONE")
                conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN IF NOT EXISTS source_indexed_at TIMESTAMP WITH TIME ZONE")
                conn.exec_driver_sql("ALTER TABLE facts ADD COLUMN IF NOT EXISTS supporting_excerpt TEXT")
                conn.commit()
        except Exception as e:
            logger.warning(f"Schema migration notice (harmless if fresh database): {e}")
