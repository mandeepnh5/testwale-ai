"""Add ID to Weak_topics and change datatype of Total_time_alloted

Revision ID: a6a7e7c20fd8
Revises: c3bbf0f61ddd
Create Date: 2025-06-02

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a6a7e7c20fd8'
down_revision = 'c3bbf0f61ddd'
branch_labels = None
depends_on = None


def upgrade():
    # --- 1. Add ID column to Weak_topics ---
    op.drop_constraint('Weak_topics_pkey', 'Weak_topics', type_='primary')
    op.add_column('Weak_topics', sa.Column('ID', sa.Integer(), primary_key=True, autoincrement=True))
    op.create_primary_key('pk_Weak_topics', 'Weak_topics', ['ID'])

    # --- 2. Change Total_time_alloted from DateTime to Integer (epoch seconds) ---
    op.alter_column(
        'Test_Summary',
        'Total_time_alloted',
        type_=sa.Integer(),
        postgresql_using='EXTRACT(EPOCH FROM "Total_time_alloted")::INTEGER',
        existing_type=sa.DateTime()
    )


def downgrade():
    # --- 2. Revert Total_time_alloted back to DateTime ---
    op.alter_column(
        'Test_Summary',
        'Total_time_alloted',
        type_=sa.DateTime(),
        postgresql_using='TO_TIMESTAMP("Total_time_alloted")',
        existing_type=sa.Integer()
    )

    # --- 1. Drop new PK and column in Weak_topics ---
    op.drop_constraint('pk_Weak_topics', 'Weak_topics', type_='primary')
    op.drop_column('Weak_topics', 'ID')
    op.create_primary_key('Weak_topics_pkey', 'Weak_topics', ['User_ID'])
