"""updating the database schema

Revision ID: b547fdd77101
Revises: c3bbf0f61ddd
Create Date: 2025-05-31 07:33:11.189636

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b547fdd77101'
down_revision: Union[str, None] = 'c3bbf0f61ddd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade():
    # Add `total_questions` to Test_Summary
    op.add_column('Test_Summary', sa.Column('total_questions', sa.Integer))

    # Add Subject, Chapter, Topic to User_Tests
    op.add_column('User_Tests', sa.Column('Subject', sa.String))
    op.add_column('User_Tests', sa.Column('Chapter', sa.String))
    op.add_column('User_Tests', sa.Column('Topic', sa.String))


def downgrade():
    # Remove columns in reverse order
    op.drop_column('User_Tests', 'Topic')
    op.drop_column('User_Tests', 'Chapter')
    op.drop_column('User_Tests', 'Subject')
    op.drop_column('Test_Summary', 'total_questions')
