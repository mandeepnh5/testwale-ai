"""
SQLAlchemy ORM models for the Genstrive backend.

Defines all primary database tables, including users, questions, test summaries, options,
user responses, performance tracking, weak topics, and extracted question data.

Attributes:
    SessionLocal (sessionmaker): SQLAlchemy session for database interaction.
    Base (declarative_base): SQLAlchemy base class for models.

Each model class represents a specific table in the PostgreSQL database.
"""
from sqlalchemy import create_engine
from sqlalchemy import Column, Integer, Float, DateTime,String, Boolean,Text, ForeignKey, CHAR, TIMESTAMP,LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import relationship
from db_fetch import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
from pydantic import BaseModel
from sqlalchemy.schema import PrimaryKeyConstraint


DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Questions(Base):
    """
    ORM model for the 'Questions' table.
    
    Stores all question metadata and content.
    """
    __tablename__ = "Questions"  # exact table name

    Question_ID = Column(Integer, primary_key=True, index=True)
    Grade = Column(String)          # was Grade/Comp_Exam, correct to Grade
    Subject = Column(String)
    Chapter = Column(String)
    Topic = Column(String)
    Question_text = Column(Text)
    Pattern = Column(String)
    Source = Column(String)
    Created_at = Column(DateTime)
    Created_by = Column(String)
    Difficulty = Column(String)
    Marks = Column(Integer)

class TestSummary(Base):
    """
    ORM model for the 'Test_Summary' table.

    Stores test metadata and summary statistics for each test taken by a user.
    """
    __tablename__ = "Test_Summary"
    
    Test_ID = Column(Integer, primary_key=True,index=True)
    User_ID = Column(Integer)
    Total_marks = Column(Integer)
    Obtained_marks = Column(Integer)
    Total_time_alloted = Column(DateTime)
    Total_time_taken = Column(DateTime)
    Started_at = Column(DateTime)
    Ended_at = Column(DateTime)
    total_questions = Column(Integer)
    # Handle special column name
    Grade = Column(String)

class MCQS_options(Base):
    """
    ORM model for the 'MCQS_options' table.

    Stores multiple-choice options for each question.
    """
    __tablename__ = "MCQS_options"
    
    Question_ID = Column(Integer, primary_key=True)
    Option_label = Column(String(1), primary_key=True)
    Option_text = Column(String)
    Is_correct = Column(Boolean)
#Base.metadata.create_all(bind=engine)

class User(Base):
    """
    ORM model for the 'User' table.

    Stores user accounts, credentials, and profile information.
    """
    __tablename__ = "User"
    User_ID = Column(Integer, primary_key=True, autoincrement=True)
    EMAIL = Column(String, unique=True)
    Phone_number = Column(String)
    User_name = Column(String)
    Password_hash = Column(String, unique=True, nullable=False)
    Role = Column(String)
    Last_Login_at = Column(DateTime)
    Enrolled_Since = Column(DateTime)


class UserMcqOptions(Base):
    """
    ORM model for the 'User_mcq_options' table.

    Stores a user's selected option for each MCQ in a test.
    """
    __tablename__ = "User_mcq_options"

    Test_ID = Column(Integer, ForeignKey("Test_Summary.Test_ID"), primary_key=True, nullable=False)
    Question_ID = Column(Integer, ForeignKey("Questions.Question_ID"), primary_key=True, nullable=False)
    Option_Label = Column(CHAR(1))
    Option_Marked = Column(Boolean)
    Is_correct = Column(Boolean)


class PerformanceSummary(Base):
    """
    ORM model for the 'Performance_Summary' table.

    Tracks performance summaries for each user and grade/exam.
    """
    __tablename__ = "Performance_Summary"

    Summary_ID = Column(Integer, primary_key=True)
    User_ID = Column(Integer, ForeignKey("User.User_ID"))
    Total_tests_taken = Column(Integer)
    Total_marks = Column(Integer)
    Avg_accuracy = Column(Integer)
    Last_test_datestamp = Column(DateTime)
    Grade = Column(String)

class WeakTopics(Base):
    """
    ORM model for the 'Weak_topics' table.

    Stores topics that a user has shown weakness in.
    """
    __tablename__ = "Weak_topics"

    ID = Column(Integer, primary_key=True)
    User_ID = Column(Integer, ForeignKey("User.User_ID"), nullable=False)
    Subject = Column(String)
    Chapter = Column(String)
    Topic = Column(String)

class User_Tests(Base):
    """
    ORM model for the 'User_Tests' table.

    Stores user answers and actions for each test question.
    """
    __tablename__ = "User_Tests"

    Test_ID = Column(Integer, ForeignKey("Test_Summary.Test_ID"), primary_key=True, nullable=False)
    Question_ID = Column(Integer, ForeignKey("Questions.Question_ID"), primary_key=True, nullable=False)
    Time_taken_to_answer = Column(TIMESTAMP)
    No_of_times_answered = Column(Integer)
    Pattern = Column(String)
    Difficulty = Column(String)
    Is_correct = Column(Boolean)
    Subject = Column(String)
    Chapter = Column(String)
    Topic = Column(String)

class Extracted_Questions(Base):
    """
    ORM model for the 'Extracted_Questions' table.

    Stores raw or imported questions before curation or further processing.
    """
    __tablename__="Extracted_Questions"
    id= Column(Integer,primary_key=True,autoincrement=True)
    Grade = Column(String)  
    Subject = Column(String)
    Chapter = Column(String)
    Topic = Column(String)
    Question_text = Column(Text)
    Pattern = Column(String)
    Source = Column(String)
    Created_at = Column(DateTime)
    Created_by = Column(String)
    Difficulty = Column(String)
    
class Short_Long_Answers(Base):
    """
    ORM model for the 'Short_Long_Answers' table.

    Stores answers and answer keywords for subjective questions.
    """
    __tablename__= "Short_Long_Answers"
    Question_ID=Column(Integer,primary_key=True)
    Answer= Column(String)
    Keywords=Column(String)
class Comp_Questions(Base):
    __tablename__ = "Comp_Questions"
    
    id = Column(Integer, primary_key=True, index=True)
    Comp_name = Column(String)
    Subject = Column(String)
    Chapter = Column(String)
    Topic = Column(String)
    Question_text = Column(Text)
    Difficulty = Column(String)
    Pattern = Column(String)
    Image_present = Column(Boolean, default=False)
    Image = Column(LargeBinary)

class UserShortLongAnswers(Base):
    __tablename__ = "User_Short_Long_answers"

    Test_ID = Column(Integer, ForeignKey("Test_Summary.Test_ID"), nullable=False)
    Question_ID = Column(Integer, ForeignKey("Questions.Question_ID"), nullable=False)
    Answer_given = Column(String)
    Is_correct = Column(Boolean)

    __table_args__ = (
        PrimaryKeyConstraint('Test_ID', 'Question_ID'),
    )


class CompMcqOption(Base):
    __tablename__ = "Comp_mcqs_options"

    id = Column(Integer, primary_key=True)
    Option_label = Column(String(1),primary_key=True)  # Single character for option label (A, B, C, D)
    Option_text = Column(String)
    is_correct = Column(Boolean)
  

class CompIntegerAnswer(Base):
    __tablename__ = "Comp_integer_answer"

    id = Column(Integer, primary_key=True)
    Answer = Column(Float)  # Using Float for double precision


class UploadedFiles(Base):
    """
    ORM model for storing uploaded PPT/PDF files.
    
    Stores file content, metadata, and user session information.
    """
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(255), unique=True, index=True, nullable=False)  # UUID string
    filename = Column(String(500), nullable=False)
    content_type = Column(String(100), nullable=False)
    file_content = Column(LargeBinary, nullable=False)  # Store file as binary data
    upload_timestamp = Column(TIMESTAMP, nullable=False)
    file_size = Column(Integer, nullable=False)  # Size in bytes
