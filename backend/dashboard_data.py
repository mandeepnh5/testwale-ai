"""
Dashboard data endpoints for Genstrive backend.

This module provides FastAPI endpoints and helper functions to fetch user-related dashboard statistics,
such as performance summaries, recent activities, progress by subject, and topics to focus on.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, case, Float
from pydantic import BaseModel
from typing import Optional, List, Dict
from sqlalchemy.orm import Session
from datetime import datetime
from models import SessionLocal, User, PerformanceSummary, TestSummary, WeakTopics, User_Tests
from auth import get_firebase_uid

# Dependency to get DB session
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

router = APIRouter()

# ✅ Unified category input
class DashboardRequest(BaseModel):
    """
    Request schema for dashboard data.

    Attributes:
        category (Optional[str]): Optional category/grade filter for dashboard data.
    """
    category: Optional[str] = None

def get_filtered_category_query(query, model_field, category):
    """
    Filter a SQLAlchemy query by category (grade or exam type).

    Args:
        query: The SQLAlchemy query object.
        model_field: The ORM model field to filter on.
        category (str): The category value to filter by.

    Returns:
        The filtered query.
    """
    """Filter by grade or exam type depending on input."""
    if category:
        return query.filter(model_field == str(category))
    return query

def get_top4_subjects_by_accuracy(db: Session, user_id: int, grade: str) -> dict:
    """
    Get the top 4 subjects for a user based on accuracy.

    Args:
        db (Session): SQLAlchemy database session.
        user_id (int): User ID.
        grade (str): Grade filter.

    Returns:
        dict: Subject to average accuracy percentage mapping.
    """
    accuracy_expr = (func.count(case((User_Tests.Is_correct == True, 1))) * 100.0 / func.count()).label("avg_accuracy_percent")

    results = (
        db.query(
            User_Tests.Subject,
            accuracy_expr
        )
        .join(TestSummary, User_Tests.Test_ID == TestSummary.Test_ID)
        .filter(
            User_Tests.Subject.isnot(None),
            User_Tests.Subject != '',
            TestSummary.User_ID == user_id,
            TestSummary.Grade == grade
        )
        .group_by(User_Tests.Subject)
        .order_by(accuracy_expr.desc())
        .limit(4)
        .all()
    )

    return {subject: round(avg_accuracy, 2) for subject, avg_accuracy in results}


@router.post('/dashboard-data')
async def dashboard(data: DashboardRequest, uid: str = Depends(get_firebase_uid), db: Session = Depends(get_db)) -> Dict:
    """
    Endpoint to fetch the main dashboard data for a user.

    Args:
        data (DashboardRequest): Dashboard request payload, including category.
        uid (str): User's Firebase UID, provided by dependency.
        db (Session): Database session, provided by dependency.

    Returns:
        dict: Dashboard data including total tests, accuracy, recent activities, progress, and weak topics.

    Raises:
        HTTPException: For missing UID or user not found.
    """
    if not uid:
        raise HTTPException(status_code=400, detail="UID is required")

    user = db.query(User).filter(User.Password_hash == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user_id = user.User_ID
    user_name = user.User_name if user.User_name else "User"

    # ➤ If category is blank or only spaces, skip query and return default values
    print("🔍 No category provided, skipping performance query.,",data.category)
    if not data.category or data.category.strip() == "":
        performance = None
        progress = {}
    else:
        # Performance summary filtering
        grade = data.category if not any(char.isdigit() for char in data.category) else (data.category[:-2] if data.category and len(data.category) > 2 else data.category)
        print(f"🔍 Filtering by grade: {grade}")
        performance_query = db.query(PerformanceSummary).filter(PerformanceSummary.User_ID == user_id)
        print(f"📊 Initial performance query: {performance_query}")
        performance_query = get_filtered_category_query(performance_query, PerformanceSummary.Grade, grade)
        print(f"📊 Filtered performance query: {performance_query}")
        performance = performance_query.order_by(PerformanceSummary.Last_test_datestamp.desc()).first()
        print(f"📈 Performance data: {performance}")

        progress = get_top4_subjects_by_accuracy(db, user_id, grade)

    # Recent tests
    tests_query = db.query(TestSummary).filter(TestSummary.User_ID == user_id)
    recent_tests = tests_query.order_by(TestSummary.Started_at.desc()).limit(3).all()

    print(f"\nFetched {len(recent_tests)} recent tests for user {user_id}:\n")
    for t in recent_tests:
        print(f"Test ID: {t.Test_ID}, Grade: {t.Grade}, Ended at: {t.Ended_at}, Marks: {t.Obtained_marks}/{t.Total_marks}")

    recent_activities = []

    for idx, test in enumerate(recent_tests, start=1):
        print(f"\nProcessing test {idx} (Test_ID: {test.Test_ID})...")

        # Get distinct subjects from User_Tests
        topics = (
            db.query(User_Tests.Topic)
            .filter(
                User_Tests.Test_ID == test.Test_ID,
                User_Tests.Topic.isnot(None),
                User_Tests.Topic != ''
            )
            .distinct()
            .all()
        )
        print(f"Raw topics query result: {topics}")

        # Flatten, deduplicate, and sort topic list
        topic_list = sorted(set(topic[0] for topic in topics))
        print(f"Processed topic list: {topic_list}")

        # Take first 2 topics and append "..." if more exist
        if len(topic_list) > 2:
            displayed_topics = topic_list[:2] + ["..."]
        else:
            displayed_topics = topic_list
        topic_str = ", ".join(displayed_topics)
        print(f"Generated topic string for title: {topic_str}")

        # Compose the title with grade if available
        title = f"{test.Grade} - {topic_str}" if test.Grade else topic_str
        print(f"Final generated title: {title}")


        score_str = f"{test.Obtained_marks}/{test.Total_marks}"
        date_str = test.Ended_at.strftime("%d %b, %H:%M") if test.Ended_at else ""
        print(f"Score: {score_str}, Date: {date_str}")

        recent_activities.append({
            "id": idx,
            "title": title,
            "score": score_str,
            "date": date_str
        })

    print("\nFinal recent_activities object:")
    for activity in recent_activities:
        print(activity)


    # Weak topics
    # Weak topics (bottom 5 chapters by accuracy, min 11 attempts)

    accuracy_expr = (
        func.sum(case((User_Tests.Is_correct == True, 1), else_=0)).cast(Float) / func.count()
    ).label("accuracy")

    total_attempts = func.count().label("total_attempts")

    weak_chapters_query = (
        db.query(
            User_Tests.Chapter,
            User_Tests.Subject,
            total_attempts,
            func.sum(case((User_Tests.Is_correct == True, 1), else_=0)).label("correct_answers"),
            accuracy_expr
        )
        .join(TestSummary, User_Tests.Test_ID == TestSummary.Test_ID)
        .filter(
            User_Tests.Chapter.isnot(None),
            TestSummary.User_ID == user_id
        )
        .group_by(User_Tests.Chapter, User_Tests.Subject)
        .having(total_attempts > 10)
        .order_by(accuracy_expr.asc())
        .limit(10)  # Fetch more to allow conditional logic
    )

    rows = weak_chapters_query.all()

    # Apply post-query logic
    topics_to_focus = []
    for idx, row in enumerate(rows, start=1):
        chapter, subject, total_attempts, correct_answers, accuracy = row
        accuracy_percent = accuracy * 100
        if accuracy_percent >= 50:
            break
        topics_to_focus.append({
            "id": idx,
            "title": f"{chapter} ({subject})",
            "accuracy": f"{int(accuracy_percent)}%",
            "progress": int(accuracy_percent),
            "subject": subject,
        })

    print(performance.Total_tests_taken if performance else "No performance data available")
    print(f'{progress} subjects to focus on')
    
    return {
        "totalTestsTaken": performance.Total_tests_taken if performance else 0,
        "AverageAccuracy": performance.Avg_accuracy if performance else 0,
        "Progress": progress,
        "recentActivities": recent_activities,
        "topicsToFocus": topics_to_focus,
        "UserName": user_name
    }

