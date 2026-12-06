"""Changing the name of Grade/Comp_exam

Revision ID: 2bcfa7745a68
Revises: ab57a8a84658
Create Date: 2025-06-04 12:54:03.273279

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2bcfa7745a68'
down_revision: Union[str, None] = 'ab57a8a84658'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    # Rename column in Questions table
    op.alter_column('Questions', 'Grade/Comp_Exam', new_column_name='Grade')

    # Rename column in Test_Summary table
    op.alter_column('Test_Summary', 'Grade/Comp_Exam', new_column_name='Grade')


def downgrade():
    # Revert back to old names
    op.alter_column('Questions', 'Grade', new_column_name='Grade/Comp_Exam')
    op.alter_column('Test_Summary', 'Grade', new_column_name='Grade/Comp_Exam')

