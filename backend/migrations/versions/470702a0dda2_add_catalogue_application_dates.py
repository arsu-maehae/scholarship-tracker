"""Add application dates to catalogue scholarships.

Revision ID: 470702a0dda2
Revises: 2a0b2c3d4e5f

All three columns are nullable with no default: existing records stay unset
until their dates are verified against the official source.
"""
from alembic import op
import sqlalchemy as sa

revision = '470702a0dda2'
down_revision = '2a0b2c3d4e5f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('scholarships', sa.Column('application_opens', sa.Date(), nullable=True))
    op.add_column('scholarships', sa.Column('application_deadline', sa.Date(), nullable=True))
    op.add_column('scholarships', sa.Column('deadline_note', sa.Text(), nullable=True))
    # A NULL on either side makes the comparison unknown, which PostgreSQL accepts.
    op.create_check_constraint(
        'ck_scholarships_application_dates', 'scholarships',
        'application_opens <= application_deadline')
    op.create_index(
        'ix_scholarships_application_deadline', 'scholarships', ['application_deadline'])


def downgrade():
    # Dropping the columns discards any dates recorded after the upgrade.
    op.drop_index('ix_scholarships_application_deadline', table_name='scholarships')
    op.drop_constraint('ck_scholarships_application_dates', 'scholarships', type_='check')
    op.drop_column('scholarships', 'deadline_note')
    op.drop_column('scholarships', 'application_deadline')
    op.drop_column('scholarships', 'application_opens')
