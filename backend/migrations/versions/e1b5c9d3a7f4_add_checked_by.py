"""Record who checked a catalogue scholarship against its official page.

Revision ID: e1b5c9d3a7f4
Revises: d4f8a1c6e2b7

NULL means the owner, which is what every earlier record was. 'assistant' means
an AI assistant did the check, and the public pages say so. No default, so no
existing record changes.
"""
from alembic import op
import sqlalchemy as sa

revision = 'e1b5c9d3a7f4'
down_revision = 'd4f8a1c6e2b7'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('scholarships', sa.Column('checked_by', sa.String(length=10), nullable=True))
    # A NULL makes the comparison unknown, which PostgreSQL accepts.
    op.create_check_constraint(
        'ck_scholarships_checked_by', 'scholarships',
        "checked_by IN ('owner', 'assistant')")


def downgrade():
    # Dropping the column loses which records an assistant checked. Their values
    # would then read as checked by the owner, so unpublish them or keep a backup.
    op.drop_constraint('ck_scholarships_checked_by', 'scholarships', type_='check')
    op.drop_column('scholarships', 'checked_by')
