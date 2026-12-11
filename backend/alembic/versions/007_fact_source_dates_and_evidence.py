"""Add source attribution dates and supporting excerpt fields to facts table

Revision ID: 007_fact_source_dates_and_evidence
Revises: 006_image_rights_protection
Create Date: 2026-12-11 20:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "007_fact_source_dates_and_evidence"
down_revision: Union[str, None] = "006_image_rights_protection"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Strictly additive nullable columns; never fabricate publication dates from created_at
    with op.batch_alter_table("facts") as batch_op:
        if not _has_column(inspector, "facts", "source_published_at"):
            batch_op.add_column(sa.Column("source_published_at", sa.String(length=64), nullable=True))
        if not _has_column(inspector, "facts", "source_modified_at"):
            batch_op.add_column(sa.Column("source_modified_at", sa.DateTime(timezone=True), nullable=True))
        if not _has_column(inspector, "facts", "source_indexed_at"):
            batch_op.add_column(sa.Column("source_indexed_at", sa.DateTime(timezone=True), nullable=True))
        if not _has_column(inspector, "facts", "supporting_excerpt"):
            batch_op.add_column(sa.Column("supporting_excerpt", sa.Text(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    with op.batch_alter_table("facts") as batch_op:
        for col_name in (
            "supporting_excerpt",
            "source_indexed_at",
            "source_modified_at",
            "source_published_at",
        ):
            if _has_column(inspector, "facts", col_name):
                batch_op.drop_column(col_name)
