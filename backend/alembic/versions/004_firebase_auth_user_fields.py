"""Add Firebase Authentication fields to users table

Revision ID: 004_firebase_auth_user_fields
Revises: 003_ai_analysis_metadata
Create Date: 2026-11-25 21:20:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "004_firebase_auth_user_fields"
down_revision: Union[str, None] = "003_ai_analysis_metadata"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(inspector, table_name: str, column_name: str) -> bool:
    return any(col["name"] == column_name for col in inspector.get_columns(table_name))


def _has_index(inspector, table_name: str, index_name: str) -> bool:
    return any(idx["name"] == index_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    with op.batch_alter_table("users") as batch_op:
        if not _has_column(inspector, "users", "firebase_uid"):
            batch_op.add_column(sa.Column("firebase_uid", sa.String(length=128), nullable=True))
        if not _has_column(inspector, "users", "email_verified"):
            batch_op.add_column(sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
        if not _has_column(inspector, "users", "last_login"):
            batch_op.add_column(sa.Column("last_login", sa.DateTime(timezone=True), nullable=True))

    inspector = sa.inspect(bind)
    if not _has_index(inspector, "users", "ix_users_firebase_uid"):
        op.create_index("ix_users_firebase_uid", "users", ["firebase_uid"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_users_firebase_uid", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("last_login")
        batch_op.drop_column("email_verified")
        batch_op.drop_column("firebase_uid")
