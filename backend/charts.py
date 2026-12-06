"""
Charts data endpoints for Genstrive backend.

This module provides FastAPI endpoints to generate participation and difficulty distribution
statistics for chart visualization. Data is aggregated by day, week, or month.
"""
from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from models import TestSummary, User_Tests, Questions, UserMcqOptions, SessionLocal
from sqlalchemy import func
from auth import get_firebase_uid

router = APIRouter(prefix="/charts", tags=["Charts"])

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

@router.post("/participation")
def get_participation_data(payload: dict = Body(...), db: Session = Depends(get_db)):
    """
    Returns number of test participations over time for charting.

    Args:
        payload (dict): Should include "period" key with value "daily", "weekly", or "monthly".
        db (Session, optional): Database session (provided by dependency).

    Returns:
        dict: Participation counts by selected period for the last 7 intervals.
    """
    period = payload.get("period", "daily")
    data = []
    now = datetime.now()

    if period == "daily":
        for i in range(7):
            day = now - timedelta(days=6 - i)
            count = db.query(TestSummary).filter(
                TestSummary.Started_at.between(day.replace(hour=0, minute=0), day.replace(hour=23, minute=59))
            ).count()
            data.append(count)

    elif period == "weekly":
        # Find the latest completed week's Sunday (or use Monday by modifying weekday logic)
        today = now.date()
        last_sunday = today - timedelta(days=today.weekday() + 1) if today.weekday() != 6 else today  # Sunday

        for i in range(6, -1, -1):  # Last 7 weeks
            start_of_week = last_sunday - timedelta(weeks=i)
            end_of_week = start_of_week + timedelta(days=6, hours=23, minutes=59, seconds=59)

            count = db.query(TestSummary).filter(
                TestSummary.Started_at.between(
                    datetime.combine(start_of_week, datetime.min.time()),
                    datetime.combine(end_of_week, datetime.max.time())
                )
            ).count()
            data.append(count)

    elif period == "monthly":
        for i in range(7):
            month = now.replace(day=1) - timedelta(days=30 * (6 - i))
            next_month = month + timedelta(days=30)
            count = db.query(TestSummary).filter(
                TestSummary.Started_at.between(month, next_month)
            ).count()
            data.append(count)

    return {"data": data}


@router.post("/difficulty")
def get_difficulty_distribution(payload: dict = Body(...), db: Session = Depends(get_db)):
    """
    Returns the distribution of question difficulty for tests taken in a selected period.

    Args:
        payload (dict): Should include "period" key with value "daily", "weekly", or "monthly".
        db (Session, optional): Database session (provided by dependency).

    Returns:
        dict: Percentage of "easy", "medium", and "hard" questions answered in the period.
    """
    period = payload.get("period", "daily")
    now = datetime.now()

    if period == "daily":
        start_date = now - timedelta(days=1)
    elif period == "weekly":
        start_date = now - timedelta(weeks=1)
    elif period == "monthly":
        start_date = now - timedelta(days=30)
    else:
        start_date = now - timedelta(days=1)

    results = db.query(Questions.Difficulty, func.count(Questions.Question_ID)).join(
        UserMcqOptions, Questions.Question_ID == UserMcqOptions.Question_ID
    ).join(
        TestSummary, UserMcqOptions.Test_ID == TestSummary.Test_ID
    ).filter(
        TestSummary.Started_at >= start_date
    ).group_by(
        Questions.Difficulty
    ).all()

    difficulty_map = {"easy": 0, "medium": 0, "hard": 0}
    total = 0
    print(results)

    for diff, count in results:
        if diff in difficulty_map:
            difficulty_map[diff] += count
            total += count
    
    print(difficulty_map, total)
    if total == 0:
        return {"easy": 0, "medium": 0, "hard": 0}

    return {
        "easy": int((difficulty_map["easy"] / total) * 100),
        "medium": int((difficulty_map["medium"] / total) * 100),
        "hard": int((difficulty_map["hard"] / total) * 100)
    }
