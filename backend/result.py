"""
Test result processing endpoints for Genstrive backend.

This module provides FastAPI routes for submitting test results, evaluating answers,
updating user performance, and tracking weak topics for personalized learning analytics.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional
from models import SessionLocal, User, TestSummary, UserMcqOptions, User_Tests, PerformanceSummary, WeakTopics, Questions, MCQS_options, Short_Long_Answers, UserShortLongAnswers,Comp_Questions, CompMcqOption, CompIntegerAnswer
from auth import get_firebase_uid
from gemini_validator import main as gemini_validate

router = APIRouter()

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

class Option(BaseModel):
    """
    Pydantic model for a question option.
    """
    text: str

class Question(BaseModel):
    """
    Pydantic model for a question in the test data.
    """
    question_id: int
    question: str
    topic: str
    chapter: str
    options: List[Option]
    answer: str

class ResultRequest(BaseModel):
    """
    Pydantic model for the result submission payload.

    Attributes:
        selectedAnswers (List[str]): List of selected answer indices of mcq's and short and long answers.
        testData (List[Question]): List of questions presented in the test.
        startTime (Optional[int]): Test start timestamp (milliseconds since epoch).
    """
    selectedAnswers: List[str]
    testData: List[Question]
    startTime: Optional[int] # timestamp from frontend
    category: Optional[str] = None  # Category of the test, e.g., "Grade 10", "Competitive Exam"

@router.post("/result")
async def post_test_results(
    payload: ResultRequest,
    uid: str = Depends(get_firebase_uid),
    db: Session = Depends(get_db),
):
    """
    Receives and processes test result data, evaluates answers, updates user stats,
    and records weak topics.

    Args:
        payload (ResultRequest): The result submission payload from the frontend.
        uid (str): User's Firebase UID (from dependency).
        db (Session): SQLAlchemy database session (from dependency).

    Returns:
        dict: Test results summary including accuracy, time taken, and topic breakdown.

    Raises:
        HTTPException: 404 if user not found.
    """
    print("🔑 UID from token:*****************************************************************", uid)
    print(payload.selectedAnswers)

    user = db.query(User).filter(User.Password_hash == uid).first()
    if not user:
        print("❌ User not found for UID:", uid)
        raise HTTPException(status_code=404, detail="User not found")
    
    user_id = user.User_ID
    print("👤 User ID:", user_id)

    start_timestamp = payload.startTime
    end_timestamp = int(datetime.now(timezone.utc).timestamp() * 1000)
    if not start_timestamp or start_timestamp > end_timestamp:
        print("⚠️ Invalid or missing startTime. Using fallback of 5 seconds.")
        start_timestamp = end_timestamp - 5000
    duration_ms = end_timestamp - start_timestamp
    duration = timedelta(milliseconds=duration_ms)

    print(f"⏱️ Duration: {duration} | Start: {start_timestamp} | End: {end_timestamp}")

    total_questions = len(payload.testData)
    attempted = 0
    correct = 0
    topic_stats = {}

    user_mcq_options = []
    user_test_entries = []
    marks_obtained = 0
    total_marks = 0
    category = None

    print('test data:++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++', payload.testData)
    user_short_long_answers = []
    for i, question in enumerate(payload.testData):
        selected = payload.selectedAnswers[i]
        
        # Detect whether this is a grade or competitive exam
        is_competitive_exam = payload.category and not any(char.isdigit() for char in payload.category)

        if is_competitive_exam:
            is_correct = None
            total_marks += 4
            db_question = db.query(Comp_Questions).filter(Comp_Questions.Question_text == question.question).first()
            if not db_question:
                print("⚠️ Comp Question not found in DB:", question.question)
                continue
            question_id = db_question.id
            question_type = db_question.Pattern
            print("🏆 Competitive Exam Mode")
            topic_stats.setdefault(question.chapter, {"totalQuestions": 0, "attemptedQuestions": 0, "correctAnswers": 0})
            topic_stats[question.chapter]["totalQuestions"] += 1
            # MCQ Evaluation
            if question_type == "MCQ" and selected.isdigit():
                selected = int(selected)
                selected_option_text = question.options[selected].text.strip()
                mcq_option = db.query(CompMcqOption).filter(
                    CompMcqOption.id == question_id,
                    CompMcqOption.Option_text == selected_option_text
                ).first()

                is_correct = mcq_option.is_correct if mcq_option else False
                attempted += 1
                if is_correct:
                    correct += 1
                    marks_obtained += 4  # You can apply +4/-1 logic here
                else:
                    marks_obtained -= 1

                topic_stats[question.chapter]["attemptedQuestions"] += 1
                if is_correct:
                    topic_stats[question.chapter]["correctAnswers"] += 1
                print(f'for question {i+1} selected option is {selected_option_text} and is_correct is {is_correct}')

            # Integer Type Evaluation
            elif question_type == "NUMERICAL" and selected.isdigit():
                selected = selected.strip()
                try:
                    selected_value = int(selected)
                except ValueError:
                    selected_value = None

                correct_answer_row = db.query(CompIntegerAnswer).filter(CompIntegerAnswer.id == question_id).first()
                correct_value = correct_answer_row.Answer if correct_answer_row else None

                is_correct = selected_value == correct_value
                attempted += 1
                if is_correct:
                    correct += 1
                    marks_obtained += 4
                else:
                    marks_obtained -= 1
                topic_stats[question.chapter]["attemptedQuestions"] += 1
                if is_correct:
                    topic_stats[question.chapter]["correctAnswers"] += 1
                print(f'for question {i+1} selected value is {selected_value} and is_correct is {is_correct}')
            user_test_entries.append(User_Tests(
                Test_ID=None,
                Question_ID=question_id,
                Time_taken_to_answer=None,
                No_of_times_answered=1,
                Pattern=db_question.Pattern,
                Difficulty=db_question.Difficulty,
                Is_correct=is_correct,
                Subject=db_question.Subject,
                Chapter=question.chapter,
                Topic=question.topic
            ))

        else:
            topic_stats.setdefault(question.chapter, {"totalQuestions": 0, "attemptedQuestions": 0, "correctAnswers": 0})
            topic_stats[question.chapter]["totalQuestions"] += 1
            # your existing code for grade-based exam processing here
            db_question = db.query(Questions).filter(Questions.Question_text == question.question).first()
            if not db_question:
                print("⚠️ Question not found in DB:", question.question)
                continue
            question_id = db_question.Question_ID
            category = db_question.Grade
            question_type = db_question.Pattern
            print('category:++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++', category)
            print("✅ Question ID:", question_id)
            print("📖 Question Type:", question_type)


            if question_type in ["MCQ", "mcq"]:
                total_marks += 1
            elif question_type in ["long answer", "Long Answer", "long_answer"]:
                total_marks += 4
            elif question_type in ["short answer", "Short Answer", "short_answer"]:
                total_marks += 2
            is_correct = None


            print(f"\n📚 Processing Question {i+1}: {question.question}")
            print("🔘 Selected answer index:", selected)

            if question_type in ["MCQ", "mcq"] and selected.isdigit():
                selected = int(selected)
                selected_option_text = question.options[selected].text.strip()

                mcq_option = db.query(MCQS_options).filter(
                    MCQS_options.Question_ID == question_id,
                    MCQS_options.Option_text == selected_option_text
                ).first()

                if mcq_option:
                    is_correct = mcq_option.Is_correct
                    attempted += 1
                    if is_correct:
                        correct += 1
                        marks_obtained+=1
                        topic_stats[question.chapter]["correctAnswers"] += 1
                    topic_stats[question.chapter]["attemptedQuestions"] += 1

                    print(f"✅ DB says this option is {'correct' if is_correct else 'incorrect'}")
                else:
                    print("❌ Selected option text not found in DB:", selected_option_text)

                user_mcq_options.append(UserMcqOptions(
                    Question_ID=question_id,
                    Option_Label=chr(65 + selected),
                    Option_Marked=True,
                    Is_correct=is_correct
                ))
                    # 🧠 If it's a string: treat it as a short/long answer response
            elif question_type in ["short answer", "Short Answer", "short_answer", "long answer", "Long Answer", "long_answer"] and selected.strip():
                answer_given = selected.strip().lower()
                is_correct = None

                db_answer = db.query(Short_Long_Answers).filter(
                    Short_Long_Answers.Question_ID == question_id
                ).first()

                if db_answer:
                    correct_answer = db_answer.Answer.strip().lower()

                    # Basic exact match or normalized comparison
                    alloted_mark = gemini_validate(
                        answer=answer_given,
                        expected_answer=correct_answer
                    )
                    if alloted_mark > 0.75:
                        mark = 2
                        is_correct = True
                    elif alloted_mark > 0.4:
                        mark = 1
                        is_correct = True
                    else:
                        mark = 0
                        is_correct = False
                    if question_type in ["long answer", "Long Answer", "long_answer"]:
                        print("📝 Long Answer Question Detected")
                        mark*=2
                    
                    marks_obtained += mark

                    attempted += 1
                    if is_correct:
                        correct += 1
                        topic_stats[question.chapter]["correctAnswers"] += 1
                    topic_stats[question.chapter]["attemptedQuestions"] += 1

                    print(f"🧾 Short/Long Answer - Given: {answer_given}")
                    print(f"🧾 Correct Answer     - DB:    {correct_answer}")
                    print(f"✅ Answer is {'correct' if is_correct else 'incorrect'}")

                    

                    user_short_long_answers.append(UserShortLongAnswers(
                        Test_ID=None,  # Will be filled later
                        Question_ID=question_id,
                        Answer_given=answer_given,
                        Is_correct=is_correct
                    ))
                else:
                    print("⚠️ No answer found in DB for short/long question.")
            print('+++++++++attempted++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++', attempted)
            user_test_entries.append(User_Tests(
                Test_ID=None,
                Question_ID=question_id,
                Time_taken_to_answer=None,
                No_of_times_answered=1,
                Pattern=db_question.Pattern,
                Difficulty=db_question.Difficulty,
                Is_correct=is_correct,
                Subject=db_question.Subject,
                Chapter=question.chapter,
                Topic=question.topic
            ))



        

    print("📝 Summary - Attempted:", attempted, "| Correct:", correct)
    print(i)

    # Determine the grade for the performance summary
    grade_for_summary = payload.category if is_competitive_exam else category

    test_summary = TestSummary(
        User_ID=user_id,
        Total_marks=total_marks,
        Obtained_marks=marks_obtained,
        Total_time_alloted=None,
        Total_time_taken = datetime.fromtimestamp(duration.total_seconds(), tz=timezone.utc),
        Started_at = datetime.fromtimestamp(start_timestamp / 1000, tz=timezone.utc),
        Ended_at = datetime.fromtimestamp(end_timestamp / 1000, tz=timezone.utc),
        total_questions=total_questions,
        Grade=grade_for_summary, 
    )
    db.add(test_summary)
    db.commit()
    db.refresh(test_summary)
    print("🧾 Test Summary ID:", test_summary.Test_ID)
    # ✅ Now insert short/long answers with valid Test_ID
    print("📝 Inserting User Test Entries and Short/Long Answers", user_short_long_answers)
    for entry in user_short_long_answers:
        entry.Test_ID = test_summary.Test_ID
        print("📝 Adding User Short/Long Answer:", entry.Answer_given)
        db.add(entry)


    for entry in user_mcq_options:
        entry.Test_ID = test_summary.Test_ID
        db.add(entry)
    # Remove duplicates before inserting
    seen_combinations = set()
    unique_user_test_entries = []

    for entry in user_test_entries:
        entry.Test_ID = test_summary.Test_ID
        key = (entry.Test_ID, entry.Question_ID)
        
        if key not in seen_combinations:
            seen_combinations.add(key)
            unique_user_test_entries.append(entry)
        else:
            print(f"⚠️ Skipping duplicate: Test_ID={entry.Test_ID}, Question_ID={entry.Question_ID}")

    # Use unique_user_test_entries instead of user_test_entries
    for entry in unique_user_test_entries:
        db.add(entry)
    print("📝 Inserting User MCQ Options:", user_test_entries)

    summary = db.query(PerformanceSummary).filter(
        PerformanceSummary.User_ID == user_id,
        PerformanceSummary.Grade == grade_for_summary
    ).first()

    if summary:
        prev_marks = summary.Total_marks
        prev_accuracy = summary.Avg_accuracy
        summary.Total_tests_taken += 1
        summary.Total_marks += total_questions
        summary.Avg_accuracy = int(((correct*100 + prev_accuracy * prev_marks) / (total_questions + prev_marks)))
        summary.Last_test_datestamp = datetime.now()
        print("📊 Updated Performance Summary")
    else:
        summary = PerformanceSummary(
            User_ID=user_id,
            Total_tests_taken=1,
            Total_marks=total_questions,
            Avg_accuracy=int((correct / total_questions) * 100) if attempted else 0,
            Last_test_datestamp=datetime.now(),
            Grade=grade_for_summary,
        )
        db.add(summary)
        print("📊 Created New Performance Summary")


    db.query(WeakTopics).filter(WeakTopics.User_ID == user_id).delete()
    print("🧹 Cleared previous weak topics")

    for topic, stats in topic_stats.items():
        if stats["attemptedQuestions"] == 0:
            continue
        accuracy = stats["correctAnswers"] / stats["attemptedQuestions"]
        if accuracy < 0.5:
            print("⚠️ Weak topic detected:", topic)
            db.add(WeakTopics(
                User_ID=user_id,
                Subject="",
                Chapter=question.chapter,
                Topic=topic
            ))

    db.commit()
    print("✅ Results saved successfully")
    print('----------------------------------------',topic_stats)

    return {
        "testResults": {
            "totalQuestions": total_questions,
            "attemptedQuestions": attempted,
            "correctAnswers": correct,
            "overallAccuracy": round((correct / total_questions) * 100, 2) if attempted else 0,
            "timeTaken": f"{int(duration.total_seconds() // 60)} min {int(duration.total_seconds() % 60)} sec",
            "topicResults": topic_stats,
            "totalmarksObtianed": marks_obtained,
            "totalmarks": total_marks
        }
    }