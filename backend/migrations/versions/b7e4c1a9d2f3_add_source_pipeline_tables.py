"""Add catalogue sources, source snapshots and the source change time.

Revision ID: b7e4c1a9d2f3
Revises: 470702a0dda2

Only adds: two new tables and one nullable column. No existing row is rewritten.
"""
from alembic import op
import sqlalchemy as sa

revision = 'b7e4c1a9d2f3'
down_revision = '470702a0dda2'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('scholarships', sa.Column('source_changed_at', sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        'catalogue_sources',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('scholarship_id', sa.Integer(),
                  sa.ForeignKey('scholarships.id', ondelete='CASCADE'), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('kind', sa.String(20), nullable=False),
        sa.Column('active', sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        # The unique index also serves lookups by scholarship_id.
        sa.UniqueConstraint('scholarship_id', 'url', name='uq_catalogue_sources_scholarship_url'),
        sa.CheckConstraint("kind IN ('primary','funding','faq','other')", name='ck_catalogue_sources_kind'),
    )

    op.create_table(
        'source_snapshots',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source_id', sa.Integer(),
                  sa.ForeignKey('catalogue_sources.id', ondelete='CASCADE'), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('http_status', sa.Integer(), nullable=True),
        sa.Column('final_url', sa.Text(), nullable=True),
        sa.Column('content_type', sa.String(100), nullable=True),
        sa.Column('content_hash', sa.String(64), nullable=True),
        sa.Column('text', sa.Text(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
    )
    op.create_index('ix_source_snapshots_source_fetched', 'source_snapshots', ['source_id', 'fetched_at'])


def downgrade():
    # Dropping these discards every stored source, snapshot and change time.
    op.drop_index('ix_source_snapshots_source_fetched', table_name='source_snapshots')
    op.drop_table('source_snapshots')
    op.drop_table('catalogue_sources')
    op.drop_column('scholarships', 'source_changed_at')
