"""Add applicant eligibility fields to catalogue scholarships.

Revision ID: d4f8a1c6e2b7
Revises: c9a1f4e7b2d8

All three columns are nullable with no default: existing records stay unknown
until their official source has been checked. NULL in open_to_thai means "not
stated, or not yet checked", which is different from false.

Text length limits live in the importer, as for the other catalogue text.
"""
from alembic import op
import sqlalchemy as sa

revision = 'd4f8a1c6e2b7'
down_revision = 'c9a1f4e7b2d8'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('scholarships', sa.Column('open_to_thai', sa.Boolean(), nullable=True))
    op.add_column('scholarships', sa.Column('eligibility_note', sa.Text(), nullable=True))
    op.add_column('scholarships', sa.Column('english_requirement', sa.Text(), nullable=True))


def downgrade():
    # Dropping the columns discards anything recorded after the upgrade.
    op.drop_column('scholarships', 'english_requirement')
    op.drop_column('scholarships', 'eligibility_note')
    op.drop_column('scholarships', 'open_to_thai')
