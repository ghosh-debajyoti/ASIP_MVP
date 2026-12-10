"""Add image usage-rights protection and external-use governance fields

Revision ID: 006_image_rights_protection
Revises: 005_source_reference_metadata
Create Date: 2026-12-10 21:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "006_image_rights_protection"
down_revision: Union[str, None] = "005_source_reference_metadata"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector, table_name: str, index_name: str) -> bool:
    return any(idx["name"] == index_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Additive, non-destructive columns only; existing usage_rights_status values
    # ('unknown', 'restricted', legacy 'known') are preserved without promoting any row to 'cleared'.
    with op.batch_alter_table("media") as batch_op:
        if not _has_column(inspector, "media", "copyright_holder"):
            batch_op.add_column(sa.Column("copyright_holder", sa.String(length=255), nullable=True))
        if not _has_column(inspector, "media", "usage_restrictions"):
            batch_op.add_column(sa.Column("usage_restrictions", sa.Text(), nullable=True))
        if not _has_column(inspector, "media", "rights_source"):
            batch_op.add_column(sa.Column("rights_source", sa.String(length=512), nullable=True))
        if not _has_column(inspector, "media", "rights_notes"):
            batch_op.add_column(sa.Column("rights_notes", sa.Text(), nullable=True))
        if not _has_column(inspector, "media", "rights_verified_by"):
            batch_op.add_column(sa.Column("rights_verified_by", sa.String(length=255), nullable=True))
        if not _has_column(inspector, "media", "rights_verified_by_id"):
            batch_op.add_column(sa.Column("rights_verified_by_id", sa.String(length=64), nullable=True))
        if not _has_column(inspector, "media", "rights_verified_at"):
            batch_op.add_column(sa.Column("rights_verified_at", sa.DateTime(timezone=True), nullable=True))
        if not _has_column(inspector, "media", "external_use_status"):
            batch_op.add_column(
                sa.Column("external_use_status", sa.String(length=32), nullable=False, server_default="not_approved")
            )
        if not _has_column(inspector, "media", "external_use_approved_by"):
            batch_op.add_column(sa.Column("external_use_approved_by", sa.String(length=255), nullable=True))
        if not _has_column(inspector, "media", "external_use_approved_at"):
            batch_op.add_column(sa.Column("external_use_approved_at", sa.DateTime(timezone=True), nullable=True))

    inspector = sa.inspect(bind)
    if not _has_index(inspector, "media", "ix_media_external_use_status"):
        op.create_index("ix_media_external_use_status", "media", ["external_use_status"], unique=False)

    with op.batch_alter_table("activity_logs") as batch_op:
        if not _has_column(inspector, "activity_logs", "audit_metadata"):
            batch_op.add_column(sa.Column("audit_metadata", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    with op.batch_alter_table("activity_logs") as batch_op:
        if _has_column(inspector, "activity_logs", "audit_metadata"):
            batch_op.drop_column("audit_metadata")

    if _has_index(inspector, "media", "ix_media_external_use_status"):
        op.drop_index("ix_media_external_use_status", table_name="media")

    with op.batch_alter_table("media") as batch_op:
        for col_name in (
            "external_use_approved_at",
            "external_use_approved_by",
            "external_use_status",
            "rights_verified_at",
            "rights_verified_by_id",
            "rights_verified_by",
            "rights_notes",
            "rights_source",
            "usage_restrictions",
            "copyright_holder",
        ):
            if _has_column(inspector, "media", col_name):
                batch_op.drop_column(col_name)
