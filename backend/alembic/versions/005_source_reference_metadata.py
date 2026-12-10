"""Add source_provider and parent_folder_id columns to media table

Revision ID: 005_source_reference_metadata
Revises: 004_firebase_auth_user_fields
Create Date: 2026-12-10 20:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "005_source_reference_metadata"
down_revision: Union[str, None] = "004_firebase_auth_user_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector, table_name: str, index_name: str) -> bool:
    return any(idx["name"] == index_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    with op.batch_alter_table("media") as batch_op:
        if not _has_column(inspector, "media", "source_provider"):
            batch_op.add_column(
                sa.Column("source_provider", sa.String(length=64), nullable=False, server_default="google_drive")
            )
        if not _has_column(inspector, "media", "parent_folder_id"):
            batch_op.add_column(sa.Column("parent_folder_id", sa.String(length=255), nullable=True))

    inspector = sa.inspect(bind)
    if not _has_index(inspector, "media", "ix_media_parent_folder_id"):
        op.create_index("ix_media_parent_folder_id", "media", ["parent_folder_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _has_index(inspector, "media", "ix_media_parent_folder_id"):
        op.drop_index("ix_media_parent_folder_id", table_name="media")
    with op.batch_alter_table("media") as batch_op:
        if _has_column(inspector, "media", "parent_folder_id"):
            batch_op.drop_column("parent_folder_id")
        if _has_column(inspector, "media", "source_provider"):
            batch_op.drop_column("source_provider")
