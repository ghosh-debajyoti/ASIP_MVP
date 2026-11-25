"""Sync models, multi-user drive_connections, auth fields, and performance indexes

Revision ID: 002_sync_models_and_indexes
Revises: 001_initial_schema
Create Date: 2026-11-25 19:55:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "002_sync_models_and_indexes"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(inspector, table_name: str) -> bool:
    return table_name in inspector.get_table_names()


def _has_column(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector, table_name: str, index_name: str) -> bool:
    return any(idx["name"] == index_name for idx in inspector.get_indexes(table_name))


def _create_index_if_missing(inspector, index_name: str, table_name: str, columns: list[str], unique: bool = False) -> None:
    if not _has_index(inspector, table_name, index_name):
        op.create_index(index_name, table_name, columns, unique=unique)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. drive_connections table
    if not _has_table(inspector, "drive_connections"):
        op.create_table(
            "drive_connections",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("app_user_id", sa.String(length=64), nullable=False),
            sa.Column("google_user_id", sa.String(length=255), nullable=True),
            sa.Column("google_email", sa.String(length=255), nullable=False),
            sa.Column("profile_picture", sa.String(length=1024), nullable=True),
            sa.Column("encrypted_access_token", sa.Text(), nullable=True),
            sa.Column("encrypted_refresh_token", sa.Text(), nullable=True),
            sa.Column("token_expiry", sa.DateTime(timezone=True), nullable=True),
            sa.Column("connection_status", sa.String(length=32), nullable=False, server_default="active"),
            sa.Column("is_cws_shared", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("scope", sa.Text(), nullable=True),
            sa.Column("connected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["app_user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        inspector = sa.inspect(bind)

    _create_index_if_missing(inspector, "ix_drive_connections_app_user_id", "drive_connections", ["app_user_id"])
    _create_index_if_missing(inspector, "ix_drive_connections_google_user_id", "drive_connections", ["google_user_id"])
    _create_index_if_missing(inspector, "ix_drive_connections_google_email", "drive_connections", ["google_email"])
    _create_index_if_missing(inspector, "ix_drive_connections_connection_status", "drive_connections", ["connection_status"])
    _create_index_if_missing(inspector, "ix_drive_connections_is_cws_shared", "drive_connections", ["is_cws_shared"])
    _create_index_if_missing(inspector, "ix_drive_conn_user_status", "drive_connections", ["app_user_id", "connection_status"])

    # 2. users additional columns
    with op.batch_alter_table("users") as batch_op:
        if not _has_column(inspector, "users", "organisation"):
            batch_op.add_column(
                sa.Column("organisation", sa.String(length=255), nullable=False, server_default="Centre for Wildlife Studies (CWS)")
            )
        if not _has_column(inspector, "users", "hashed_password"):
            batch_op.add_column(sa.Column("hashed_password", sa.String(length=255), nullable=True))
        if not _has_column(inspector, "users", "activation_token"):
            batch_op.add_column(sa.Column("activation_token", sa.String(length=255), nullable=True))
        if not _has_column(inspector, "users", "activation_token_expires"):
            batch_op.add_column(sa.Column("activation_token_expires", sa.DateTime(timezone=True), nullable=True))
        if not _has_column(inspector, "users", "is_activated"):
            batch_op.add_column(sa.Column("is_activated", sa.Boolean(), nullable=False, server_default=sa.true()))

    inspector = sa.inspect(bind)
    _create_index_if_missing(inspector, "ix_users_activation_token", "users", ["activation_token"])

    # 3. media additional columns and composite indexes
    with op.batch_alter_table("media") as batch_op:
        if not _has_column(inspector, "media", "owner_user_id"):
            batch_op.add_column(sa.Column("owner_user_id", sa.String(length=64), nullable=True))
        if not _has_column(inspector, "media", "drive_connection_id"):
            batch_op.add_column(sa.Column("drive_connection_id", sa.String(length=64), nullable=True))
        if not _has_column(inspector, "media", "is_shared"):
            batch_op.add_column(sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false()))

    inspector = sa.inspect(bind)
    _create_index_if_missing(inspector, "ix_media_owner_user_id", "media", ["owner_user_id"])
    _create_index_if_missing(inspector, "ix_media_drive_connection_id", "media", ["drive_connection_id"])
    _create_index_if_missing(inspector, "ix_media_is_shared", "media", ["is_shared"])
    _create_index_if_missing(inspector, "ix_media_search_composite", "media", ["species_common", "location", "photographer"])
    _create_index_if_missing(inspector, "ix_media_scope_status", "media", ["owner_user_id", "is_shared", "review_status"])
    _create_index_if_missing(inspector, "ix_media_type_status", "media", ["media_type", "review_status"])
    _create_index_if_missing(inspector, "ix_media_created_at", "media", ["created_at"])

    # 4. media_tags composite indexes
    _create_index_if_missing(inspector, "ix_media_tags_status_lookup", "media_tags", ["verification_status", "tag_name"])
    _create_index_if_missing(inspector, "ix_media_tags_media_status", "media_tags", ["media_id", "verification_status"])

    # 5. facts composite indexes
    _create_index_if_missing(inspector, "ix_facts_source_drive_file_id", "facts", ["source_drive_file_id"])
    _create_index_if_missing(inspector, "ix_facts_category_status", "facts", ["category", "approval_status"])
    _create_index_if_missing(inspector, "ix_facts_status_updated", "facts", ["approval_status", "updated_at"])

    # 6. activity_logs indexes
    _create_index_if_missing(inspector, "ix_activity_logs_user_id", "activity_logs", ["user_id"])
    _create_index_if_missing(inspector, "ix_activity_logs_entity_id", "activity_logs", ["entity_id"])
    _create_index_if_missing(inspector, "ix_activity_lookup", "activity_logs", ["entity_type", "created_at"])
    _create_index_if_missing(inspector, "ix_activity_user_created", "activity_logs", ["user_id", "created_at"])

    # 7. sync_logs index
    _create_index_if_missing(inspector, "ix_sync_logs_started_at", "sync_logs", ["started_at"])


def downgrade() -> None:
    op.drop_index("ix_sync_logs_started_at", table_name="sync_logs")
    op.drop_index("ix_activity_user_created", table_name="activity_logs")
    op.drop_index("ix_activity_lookup", table_name="activity_logs")
    op.drop_index("ix_activity_logs_entity_id", table_name="activity_logs")
    op.drop_index("ix_activity_logs_user_id", table_name="activity_logs")
    op.drop_index("ix_facts_status_updated", table_name="facts")
    op.drop_index("ix_facts_category_status", table_name="facts")
    op.drop_index("ix_facts_source_drive_file_id", table_name="facts")
    op.drop_index("ix_media_tags_media_status", table_name="media_tags")
    op.drop_index("ix_media_tags_status_lookup", table_name="media_tags")
    op.drop_index("ix_media_created_at", table_name="media")
    op.drop_index("ix_media_type_status", table_name="media")
    op.drop_index("ix_media_scope_status", table_name="media")
    op.drop_index("ix_media_search_composite", table_name="media")
    op.drop_index("ix_media_is_shared", table_name="media")
    op.drop_index("ix_media_drive_connection_id", table_name="media")
    op.drop_index("ix_media_owner_user_id", table_name="media")
    with op.batch_alter_table("media") as batch_op:
        batch_op.drop_column("is_shared")
        batch_op.drop_column("drive_connection_id")
        batch_op.drop_column("owner_user_id")
    op.drop_index("ix_users_activation_token", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("is_activated")
        batch_op.drop_column("activation_token_expires")
        batch_op.drop_column("activation_token")
        batch_op.drop_column("hashed_password")
        batch_op.drop_column("organisation")
    op.drop_table("drive_connections")
