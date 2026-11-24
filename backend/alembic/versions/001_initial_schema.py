"""Initial schema creation

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-24 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. users
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('google_user_id', sa.String(length=255), nullable=True),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=32), nullable=False, server_default='viewer'),
        sa.Column('profile_image', sa.String(length=512), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_google_user_id', 'users', ['google_user_id'], unique=True)

    # 2. media
    op.create_table(
        'media',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('drive_file_id', sa.String(length=255), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('mime_type', sa.String(length=128), nullable=False),
        sa.Column('media_type', sa.String(length=32), nullable=False),
        sa.Column('drive_url', sa.String(length=1024), nullable=False),
        sa.Column('thumbnail_url', sa.String(length=1024), nullable=False),
        sa.Column('preview_url', sa.String(length=1024), nullable=True),
        sa.Column('file_size_bytes', sa.BigInteger(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('species_common', sa.String(length=255), nullable=True),
        sa.Column('species_scientific', sa.String(length=255), nullable=True),
        sa.Column('location', sa.String(length=255), nullable=True),
        sa.Column('capture_date', sa.String(length=32), nullable=True),
        sa.Column('photographer', sa.String(length=255), nullable=True),
        sa.Column('programme', sa.String(length=255), nullable=True),
        sa.Column('keywords', sa.JSON(), nullable=False),
        sa.Column('usage_rights_status', sa.String(length=32), nullable=False, server_default='unknown'),
        sa.Column('usage_license', sa.String(length=255), nullable=True),
        sa.Column('credit_requirements', sa.Text(), nullable=True),
        sa.Column('consent_status', sa.Text(), nullable=True),
        sa.Column('review_status', sa.String(length=32), nullable=False, server_default='pending'),
        sa.Column('source_created_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('source_modified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_synced_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_media_drive_file_id', 'media', ['drive_file_id'], unique=True)
    op.create_index('ix_media_file_name', 'media', ['file_name'], unique=False)
    op.create_index('ix_media_media_type', 'media', ['media_type'], unique=False)
    op.create_index('ix_media_species_common', 'media', ['species_common'], unique=False)
    op.create_index('ix_media_species_scientific', 'media', ['species_scientific'], unique=False)
    op.create_index('ix_media_location', 'media', ['location'], unique=False)
    op.create_index('ix_media_photographer', 'media', ['photographer'], unique=False)
    op.create_index('ix_media_programme', 'media', ['programme'], unique=False)
    op.create_index('ix_media_review_status', 'media', ['review_status'], unique=False)
    op.create_index('ix_media_usage_rights_status', 'media', ['usage_rights_status'], unique=False)

    # 3. media_tags
    op.create_table(
        'media_tags',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('media_id', sa.String(length=64), nullable=False),
        sa.Column('tag_name', sa.String(length=128), nullable=False),
        sa.Column('tag_source', sa.String(length=32), nullable=False, server_default='ai'),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('verification_status', sa.String(length=32), nullable=False, server_default='pending'),
        sa.Column('reviewed_by', sa.String(length=255), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['media_id'], ['media.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_media_tags_media_id', 'media_tags', ['media_id'], unique=False)
    op.create_index('ix_media_tags_tag_name', 'media_tags', ['tag_name'], unique=False)
    op.create_index('ix_media_tags_verification_status', 'media_tags', ['verification_status'], unique=False)

    # 4. facts
    op.create_table(
        'facts',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('fact_value', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(length=64), nullable=False),
        sa.Column('reporting_period', sa.String(length=128), nullable=False),
        sa.Column('source_document_name', sa.String(length=255), nullable=False),
        sa.Column('source_drive_file_id', sa.String(length=255), nullable=True),
        sa.Column('source_url', sa.String(length=1024), nullable=False),
        sa.Column('approval_status', sa.String(length=32), nullable=False, server_default='pending'),
        sa.Column('approved_by', sa.String(length=255), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_facts_title', 'facts', ['title'], unique=False)
    op.create_index('ix_facts_category', 'facts', ['category'], unique=False)
    op.create_index('ix_facts_approval_status', 'facts', ['approval_status'], unique=False)
    op.create_index('ix_facts_reporting_period', 'facts', ['reporting_period'], unique=False)

    # 5. fact_versions
    op.create_table(
        'fact_versions',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('fact_id', sa.String(length=64), nullable=False),
        sa.Column('previous_value', sa.Text(), nullable=True),
        sa.Column('new_value', sa.Text(), nullable=True),
        sa.Column('previous_status', sa.String(length=32), nullable=True),
        sa.Column('new_status', sa.String(length=32), nullable=True),
        sa.Column('changed_by', sa.String(length=255), nullable=True),
        sa.Column('change_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['fact_id'], ['facts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_fact_versions_fact_id', 'fact_versions', ['fact_id'], unique=False)

    # 6. activity_logs
    op.create_table(
        'activity_logs',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=True),
        sa.Column('user_name', sa.String(length=255), nullable=False),
        sa.Column('user_role', sa.String(length=64), nullable=False),
        sa.Column('action', sa.String(length=64), nullable=False),
        sa.Column('action_label', sa.String(length=255), nullable=False),
        sa.Column('entity_type', sa.String(length=64), nullable=False),
        sa.Column('entity_id', sa.String(length=64), nullable=False),
        sa.Column('entity_title', sa.String(length=255), nullable=False),
        sa.Column('details', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_activity_logs_action', 'activity_logs', ['action'], unique=False)
    op.create_index('ix_activity_logs_entity_type', 'activity_logs', ['entity_type'], unique=False)
    op.create_index('ix_activity_logs_created_at', 'activity_logs', ['created_at'], unique=False)

    # 7. sync_logs
    op.create_table(
        'sync_logs',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('sync_type', sa.String(length=64), nullable=False, server_default='manual'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='running'),
        sa.Column('files_scanned', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('files_added', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('files_updated', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('files_skipped', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_details', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('triggered_by', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sync_logs_status', 'sync_logs', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table('sync_logs')
    op.drop_table('activity_logs')
    op.drop_table('fact_versions')
    op.drop_table('facts')
    op.drop_table('media_tags')
    op.drop_table('media')
    op.drop_table('users')
