"""Creating the Database

Revision ID: c3bbf0f61ddd
Revises: 
Create Date: 2025-05-30 16:41:15.694597

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c3bbf0f61ddd'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    # --- Tables ---
    op.create_table('User',
        sa.Column('User_ID', sa.Integer, primary_key=True),
        sa.Column('EMAIL', sa.String, unique=True),
        sa.Column('Phone_number', sa.BigInteger),
        sa.Column('User_name', sa.String),
        sa.Column('Password_hash', sa.String),
        sa.Column('Role', sa.String),
        sa.Column('Last_Login_at', sa.DateTime),
        sa.Column('Enrolled_Since', sa.DateTime)
    )

    op.create_table('Questions',
        sa.Column('Question_ID', sa.Integer, primary_key=True),
        sa.Column('Grade/Comp_Exam', sa.String),
        sa.Column('Subject', sa.String),
        sa.Column('Chapter', sa.String),
        sa.Column('Topic', sa.String),
        sa.Column('Question_text', sa.Text),
        sa.Column('Pattern', sa.String),
        sa.Column('Source', sa.String),
        sa.Column('Created_at', sa.DateTime),
        sa.Column('Created_by', sa.String),
        sa.Column('Difficulty', sa.String),
        sa.Column('Marks', sa.Integer)
    )

    op.create_table('MCQS_options',
        sa.Column('Question_ID', sa.Integer, sa.ForeignKey('Questions.Question_ID'), primary_key=True),
        sa.Column('Option_label', sa.CHAR, primary_key=True),
        sa.Column('Option_text', sa.String),
        sa.Column('Is_correct', sa.Boolean)
    )

    op.create_table('Short_Long_Answers',
        sa.Column('Question_ID', sa.Integer, sa.ForeignKey('Questions.Question_ID'), primary_key=True),
        sa.Column('Answer', sa.Text),
        sa.Column('Keywords', postgresql.ARRAY(sa.String))
    )

    op.create_table('Test_Summary',
        sa.Column('Test_ID', sa.Integer, primary_key=True),
        sa.Column('User_ID', sa.Integer, sa.ForeignKey('User.User_ID')),
        sa.Column('Total_marks', sa.Integer),
        sa.Column('Obtained_marks', sa.Integer),
        sa.Column('Total_time_alloted', sa.DateTime),
        sa.Column('Total_time_taken', sa.DateTime),
        sa.Column('Started_at', sa.DateTime),
        sa.Column('Ended_at', sa.DateTime),
        sa.Column('Grade/Comp_Exam', sa.String)
    )

    op.create_table('User_Tests',
        sa.Column('Test_ID', sa.Integer, sa.ForeignKey('Test_Summary.Test_ID'), primary_key=True),
        sa.Column('Question_ID', sa.Integer, sa.ForeignKey('Questions.Question_ID'), primary_key=True),
        sa.Column('Time_taken_to_answer', sa.DateTime),
        sa.Column('No_of_times_answered', sa.Integer),
        sa.Column('Pattern', sa.String),
        sa.Column('Difficulty', sa.String),
        sa.Column('Is_correct', sa.Boolean)
    )

    op.create_table('User_mcq_options',
        sa.Column('Test_ID', sa.Integer, sa.ForeignKey('Test_Summary.Test_ID'), primary_key=True),
        sa.Column('Question_ID', sa.Integer, sa.ForeignKey('Questions.Question_ID'), primary_key=True),
        sa.Column('Option_Label', sa.CHAR),
        sa.Column('Option_Marked', sa.Boolean),
        sa.Column('Is_correct', sa.Boolean)
    )

    op.create_table('User_Short_Long_answers',
        sa.Column('Test_ID', sa.Integer, sa.ForeignKey('Test_Summary.Test_ID'), primary_key=True),
        sa.Column('Question_ID', sa.Integer, sa.ForeignKey('Questions.Question_ID'), primary_key=True),
        sa.Column('Answer_given', sa.Text),
        sa.Column('Is_correct', sa.Boolean)
    )

    op.create_table('Performance_Summary',
        sa.Column('Summary_ID', sa.Integer, primary_key=True),
        sa.Column('User_ID', sa.Integer, sa.ForeignKey('User.User_ID')),
        sa.Column('Total_tests_taken', sa.Integer),
        sa.Column('Total_marks', sa.Integer),
        sa.Column('Avg_accuracy', sa.Integer),
        sa.Column('Last_test_datestamp', sa.DateTime),
        sa.Column('Grade', sa.String)
    )

    op.create_table('Activity_log',
        sa.Column('Log_ID', sa.Integer, primary_key=True),
        sa.Column('User_ID', sa.Integer, sa.ForeignKey('User.User_ID')),
        #sa.Column('Metadata', sa.String),
        sa.Column('Time_Stamp', sa.DateTime),
        #sa.Column('Action', sa.String)
    )

    op.create_table('Error_log',
        sa.Column('Error_ID', sa.Integer, primary_key=True),
        sa.Column('Service_name', sa.String),
        sa.Column('Error_message', sa.Text),
        sa.Column('Stack_trace', sa.Text),
        sa.Column('Occured_at', sa.DateTime),
        sa.Column('Severity', sa.String)
    )

    op.create_table('Weak_topics',
        sa.Column('User_ID', sa.String, primary_key=True),
        sa.Column('Subject', sa.String),
        sa.Column('Chapter', sa.String),
        sa.Column('Topic', sa.Integer)
    )

def downgrade():
    op.drop_table('Weak_topics')
    op.drop_table('Error_log')
    op.drop_table('Activity_log')
    op.drop_table('Performance_Summary')
    op.drop_table('User_Short_Long_answers')
    op.drop_table('User_mcq_options')
    op.drop_table('User_Tests')
    op.drop_table('Test_Summary')
    op.drop_table('Short_Long_Answers')
    op.drop_table('MCQS_options')
    op.drop_table('Questions')
    op.drop_table('User')