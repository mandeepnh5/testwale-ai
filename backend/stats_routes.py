"""
Statistics endpoints for Genstrive backend.

This module provides FastAPI routes to fetch aggregate statistics for users and tests,
filtered by date range and/or category (grade/exam). Used for admin/statistics dashboards.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from models import SessionLocal
from typing import Optional

stats_router = APIRouter()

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

@stats_router.get("/stats")
def get_filtered_stats(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db)
):
    """
    Returns total users and total tests, filtered by optional date range and category.

    Args:
        start_date (Optional[str]): Start date for filtering (YYYY-MM-DD or full timestamp).
        end_date (Optional[str]): End date for filtering (YYYY-MM-DD or full timestamp).
        category (Optional[str]): Grade or exam filter.
        db (Session): SQLAlchemy database session (provided by dependency).

    Returns:
        dict: Dictionary with "total_users" and "total_tests" keys.
    """
    user_sql = 'SELECT COUNT(*) FROM "User" WHERE "Role" = :role'
    user_params = {"role": "student"}

    if start_date and end_date:
        user_sql += ' AND "Last_Login_at" BETWEEN CAST(:start AS TIMESTAMP) AND CAST(:end AS TIMESTAMP)'
        user_params.update({"start": start_date, "end": end_date})

    test_sql = 'SELECT COUNT(*) FROM "Test_Summary" WHERE 1=1'
    test_params = {}

    if start_date and end_date:
        test_sql += ' AND "Started_at" BETWEEN CAST(:start AS TIMESTAMP) AND CAST(:end AS TIMESTAMP)'
        test_params.update({"start": start_date, "end": end_date})

    if category and category not in ("All Grades", "All Exams"):
        test_sql += ' AND "Grade" = :category'
        test_params["category"] = category

    user_count = db.execute(text(user_sql), user_params).scalar()
    test_count = db.execute(text(test_sql), test_params).scalar()

    return {
        "total_users": user_count,
        "total_tests": test_count
    }


