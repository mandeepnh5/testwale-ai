"""
Question addition endpoints for the Genstrive backend.

This module provides FastAPI routes and schemas to add various types of questions,
including multiple-choice questions (MCQs), to the database.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models import SessionLocal, Questions, MCQS_options
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

router = APIRouter()

def get_db():
    """
    Dependency to provide a SQLAlchemy database session.

    Yields:
        Session: SQLAlchemy database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class MCQOptionSchema(BaseModel):
    """
    Schema for an MCQ option.

    Attributes:
        option_text (str): The text of the MCQ option.
        is_correct (bool): Indicates if this option is correct.
        option_label (str): The label for the option (e.g., 'A', 'B').
    """
    option_text: str
    is_correct: bool
    option_label: str

class QuestionCreateSchema(BaseModel):
    """
    Schema for creating a new question.

    Attributes:
        grade (Optional[str]): Grade for which the question is intended.
        subject (str): Subject of the question.
        question_text (str): The question statement.
        pattern (Optional[str]): The pattern/category of the question.
        difficulty (str): Difficulty level.
        question_type (str): Type of question (e.g., 'multiple_choice').
        options (Optional[List[MCQOptionSchema]]): List of MCQ options.
        correct_option (Optional[int]): Index of the correct option.
        answer (Optional[str]): Correct answer for non-MCQ questions.
    """
    grade: Optional[str] = None
    subject: str
    question_text: str
    pattern: Optional[str] = None
    difficulty: str
    question_type: str
    options: Optional[List[MCQOptionSchema]] = None
    correct_option: Optional[int] = None
    answer: Optional[str] = None

@router.post("/add-question")
def add_question(question: QuestionCreateSchema, db: Session = Depends(get_db)):
    """
    Adds a new question (MCQ or other) to the database.

    Args:
        question (QuestionCreateSchema): The question and its details.
        db (Session, optional): Database session (provided by dependency).

    Returns:
        dict: Success status and the ID of the newly created question.
    """
    # Insert question to Questions table
    new_question = Questions(
        Grade=question.grade,
        Subject=question.subject,
        Question_text=question.question_text,
        Pattern=question.pattern or question.question_type,
        Difficulty=question.difficulty,
        Created_at=datetime.utcnow()
    )
    db.add(new_question)
    db.commit()
    db.refresh(new_question)

    # If MCQ, insert options
    if question.question_type == "multiple_choice" and question.options:
        for idx, opt in enumerate(question.options):
            mcq_option = MCQS_options(
                Question_ID=new_question.Question_ID,
                Option_label=chr(65 + idx),  # A, B, C, D...
                Option_text=opt.option_text,
                Is_correct=opt.is_correct
            )
            db.add(mcq_option)
        db.commit()

    return {"success": True, "question_id": new_question.Question_ID}