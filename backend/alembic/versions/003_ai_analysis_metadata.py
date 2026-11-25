"""Add AI image analysis metadata and tracking fields

Revision ID: 003_ai_analysis_metadata
Revises: 002_sync_models_and_indexes
Create Date: 2026-11-25 20:05:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "003_ai_analysis_metadata"
down_revision: Union[str, None] = "002_sync_models_and_indexes"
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
        if not _has_column(inspector, "media", "ai_analysis_status"):
            batch_op.add_column(sa.Column("ai_analysis_status", sa.String(length=32), nullable=False, server_default="not_analyzed"))
        if not _has_column(inspector, "media", "ai_model"):
            batch_op.add_column(sa.Column("ai_model", sa.String(length=128), nullable=True))
        if not _has_column(inspector, "media", "ai_processing_ms"):
            batch_op.add_column(sa.Column("ai_processing_ms", sa.Integer(), nullable=True))
        if not _has_column(inspector, "media", "ai_image_hash"):
            batch_op.add_column(sa.Column("ai_image_hash", sa.String(length=64), nullable=True))
        if not _has_column(inspector, "media", "ai_analyzed_at"):
            batch_op.add_column(sa.Column("ai_analyzed_at", sa.DateTime(timezone=True), nullable=True))
        if not _has_column(inspector, "media", "ai_error_message"):
            batch_op.add_column(sa.Column("ai_error_message", sa.Text(), nullable=True))
        if not _has_column(inspector, "media", "ai_categories"):
            batch_op.add_column(sa.Column("ai_categories", sa.JSON(), nullable=False, server_default="[]"))
        if not _has_column(inspector, "media", "ai_wildlife_metadata"):
            batch_op.add_column(sa.Column("ai_wildlife_metadata", sa.JSON(), nullable=True))

    inspector = sa.inspect(bind)
    if not _has_index(inspector, "media", "ix_media_ai_analysis_status"):
        op.create_index("ix_media_ai_analysis_status", "media", ["ai_analysis_status"])
    if not _has_index(inspector, "media", "ix_media_ai_image_hash"):
        op.create_index("ix_media_ai_image_hash", "media", ["ai_image_hash"])

    with op.batch_alter_table("media_tags") as batch_op:
        if not _has_column(inspector, "media_tags", "tag_category"):
            batch_op.add_column(sa.Column("tag_category", sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("media_tags") as batch_op:
        batch_op.drop_column("tag_category")

    op.drop_index("ix_media_ai_image_hash", table_name="media")
    op.drop_index("ix_media_ai_analysis_status", table_name="media")

    with op.batch_alter_table("media") as batch_op:
        batch_op.drop_column("ai_wildlife_metadata")
        batch_op.drop_column("ai_categories")
        batch_op.drop_column("ai_error_message")
        batch_op.drop_column("ai_analyzed_at")
        batch_op.drop_column("ai_image_hash")
        batch_op.drop_column("ai_processing_ms")
        batch_op.drop_column("ai_model")
        batch_op.drop_column("ai_analysis_status")
