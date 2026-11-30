"""Add extraction runs: draft proposals with evidence, kept beside the catalogue.

Revision ID: c9a1f4e7b2d8
Revises: b7e4c1a9d2f3

Only adds one table. No existing table or row is changed.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'c9a1f4e7b2d8'
down_revision = 'b7e4c1a9d2f3'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'extraction_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('snapshot_id', sa.Integer(),
                  sa.ForeignKey('source_snapshots.id', ondelete='CASCADE'), nullable=False),
        sa.Column('extractor', sa.String(20), nullable=False),
        sa.Column('model', sa.String(100), nullable=False),
        sa.Column('prompt_version', sa.String(40), nullable=False),
        sa.Column('input_hash', sa.String(64), nullable=False),
        sa.Column('input_chars', sa.Integer(), nullable=False),
        sa.Column('input_truncated', sa.Boolean(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('duration_ms', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(10), nullable=False),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('proposed', postgresql.JSONB(), nullable=False),
        sa.Column('rejected', postgresql.JSONB(), nullable=False),
        sa.Column('tokens_in', sa.Integer(), nullable=True),
        sa.Column('tokens_out', sa.Integer(), nullable=True),
        sa.CheckConstraint("extractor IN ('pattern','gemini','ollama')", name='ck_extraction_runs_extractor'),
        sa.CheckConstraint("status IN ('ok','failed')", name='ck_extraction_runs_status'),
    )
    op.create_index('ix_extraction_runs_snapshot_extractor', 'extraction_runs', ['snapshot_id', 'extractor'])


def downgrade():
    # Dropping this discards every stored proposal. Catalogue facts are not stored here.
    op.drop_index('ix_extraction_runs_snapshot_extractor', table_name='extraction_runs')
    op.drop_table('extraction_runs')
