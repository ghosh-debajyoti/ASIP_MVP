import logging
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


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

                # Inspect drive_connections table
                res_drive = conn.exec_driver_sql("PRAGMA table_info(drive_connections)").fetchall()
                drive_cols = {row[1] for row in res_drive}
                if drive_cols:
                    if "start_page_token" not in drive_cols:
                        conn.exec_driver_sql("ALTER TABLE drive_connections ADD COLUMN start_page_token VARCHAR(255)")

                conn.commit()

            elif dialect in ("postgresql", "postgres"):
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS organisation VARCHAR(255) DEFAULT 'Centre for Wildlife Studies (CWS)'")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS hashed_password VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS activation_token VARCHAR(255)")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS activation_token_expires TIMESTAMP WITH TIME ZONE")
                conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_activated BOOLEAN DEFAULT TRUE")

                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS owner_user_id VARCHAR(64)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS drive_connection_id VARCHAR(64)")
                conn.exec_driver_sql("ALTER TABLE media ADD COLUMN IF NOT EXISTS is_shared BOOLEAN DEFAULT FALSE")

                conn.exec_driver_sql("ALTER TABLE drive_connections ADD COLUMN IF NOT EXISTS start_page_token VARCHAR(255)")
                conn.commit()
        except Exception as e:
            logger.warning(f"Schema migration notice (harmless if fresh database): {e}")
