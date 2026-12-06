"""
Performance endpoints for Genstrive backend.

This module provides FastAPI routes to fetch top performers for a given exam/grade.
It queries user performance summaries and returns the top students by total marks.

Endpoints:
    - /top-performers-by-exam: Get top N performers by exam (grade).
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from models import SessionLocal, PerformanceSummary, User
from pydantic import BaseModel

router = APIRouter()

class ExamRequest(BaseModel):
    """
    Request schema for fetching top performers by exam.

    Attributes:
        exam (str): The exam or grade identifier.
        limit (int): The maximum number of top performers to return (default 5).
    """
    exam: str
    limit: int = 5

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

@router.post("/top-performers-by-exam")
def get_top_performers_by_exam(payload: ExamRequest, db: Session = Depends(get_db)):
    """
    Returns the top performers for a given exam (grade).

    Args:
        payload (ExamRequest): The request data containing the exam and limit.
        db (Session, optional): Database session (provided by dependency).

    Returns:
        dict: A list of performers with name, date, marks, and exam.
    """
    query = (
        db.query(PerformanceSummary, User)
        .join(User, PerformanceSummary.User_ID == User.User_ID)
        .filter(PerformanceSummary.Grade == payload.exam)  # assuming exam is stored in 'Grade'
        .order_by(PerformanceSummary.Total_marks.desc(), PerformanceSummary.Last_test_datestamp.desc())
        .limit(payload.limit)
    )

    performers = []
    for perf, user in query.all():
        performers.append({
            "name": user.User_name or "N/A",
            "date": perf.Last_test_datestamp.strftime("%b %d, %Y") if perf.Last_test_datestamp else "",
            "marks": str(perf.Total_marks or 0),
            "exam": perf.Grade
        })

    return {"performers": performers}
