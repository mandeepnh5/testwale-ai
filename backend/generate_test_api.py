#optimised code
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import or_
from collections import defaultdict
from fastapi import status
import subprocess
import json
import os
from sqlalchemy.orm import Session
from generate_new_qs import generateLLMqs
import random
import datetime
import models
from fastapi import Request
from collections import defaultdict
from firebase_admin import auth as firebase_auth, credentials, initialize_app
import base64
cred = credentials.Certificate("./firebase-adminsdk.json")
initialize_app(cred)
async def get_firebase_uid(request: Request) -> str:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid token")

    token = auth_header.split(" ")[1]
    print(f"Token received: {token}")
    try:
        print("Verifying Firebase token...")
        decoded_token = firebase_auth.verify_id_token(token)
        if decoded_token is None:
            print("Token verification failed: No decoded token")
        print(f"Decoded token: {decoded_token}")
        return decoded_token["uid"]
    except Exception as e:
        print(f"Firebase token verification failed: {e}")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Firebase token")
    

router = APIRouter()


class TestRequirements(BaseModel):
    subjects: Optional[List[str]] = None  # Subjects can be optional
    selectedTopics: Optional[List[str]]=None
    difficulties: Optional[List[str]]=None  
    numQuestions:Optional[int]=None 
    time: Optional[int]=None   
    selectedQuestionTypes: Optional[List[str]]=None
    page: Optional[int] = 1  # Page number for pagination (default: 1)
    questionsPerPage: Optional[int] = 5  # Questions per page (default: 5)

class GenerateTestRequest(BaseModel):
    requestData: TestRequirements
    category: str 
    startTime: datetime.datetime 
class GenerateTopics(BaseModel):
    subjects: List[str]
    category: str

@router.post('/generate-test/topics')
async def get_unique_topics_grouped(req:GenerateTopics,uid: str= Depends(get_firebase_uid)):
    db = models.SessionLocal()
    try:
        if any(char.isdigit() for char in req.category[:-2]) and len(req.subjects)!=0:
            print(f"Received request for topics with subjects: {req.subjects} and category: {req.category}")
            # Remove last two characters from category like "10TH" -> "10"
            grade = req.category[:-2] if len(req.category) > 2 else req.category
            # Build a list of filters for subjects
            subject_filters = []
            for subject in req.subjects:
                if subject.lower().startswith("math"):
                    subject_filters.append(models.Extracted_Questions.Subject.ilike("math%"))
                elif subject.lower().startswith("bio"):
                    subject_filters.append(models.Extracted_Questions.Subject.ilike("bio%"))
                else:
                    subject_filters.append(models.Extracted_Questions.Subject == subject.lower())
            rows = db.query(models.Extracted_Questions.Chapter)\
                .filter(
                    or_(*subject_filters),
                    models.Extracted_Questions.Grade == grade
                ).distinct().all()
            topics= [row[0] for row in rows]
            print(f"Found {len(topics)} unique topics for subjects {req.subjects} in grade {grade}")
            print(topics)
            return {'TopicsList':topics}
        else:
            return {'TopicsList': []}

    except Exception as e:
        print(f"🔥 ERROR in /generate-test/topics: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
    finally:
        db.close()


@router.post('/generate-test')
async def start_test(request: GenerateTestRequest, uid: str= Depends(get_firebase_uid)):
    db=models.SessionLocal()
    total_marks = 0
    page = 1
    questions_per_page = 5 
    total_pages = 1
    has_next = False
    has_prev = False
    total_questions = 0
    
    try:
        req = request.requestData
        user = db.query(models.User).filter(models.User.Password_hash == uid).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        if any(char.isdigit() for char in request.category[:-2]):
            # Calculate questions per page dynamically based on user request
            page = req.page or 1
            total_target_questions = req.numQuestions if req.numQuestions and req.numQuestions > 0 else 5
            
            # For the last page, calculate remaining questions to avoid over-generation
            questions_delivered_so_far = (page - 1) * 5
            remaining_questions = total_target_questions - questions_delivered_so_far
            
            # Determine how many questions to generate for this page
            if remaining_questions <= 0:
                # No more questions needed
                print(f"All {total_target_questions} questions already delivered")
                return {
                    "sampleData": [],
                    "pagination": {
                        "currentPage": page,
                        "totalPages": (total_target_questions + 4) // 5,  # Round up
                        "hasNext": False,
                        "hasPrev": page > 1,
                        "totalQuestions": total_target_questions,
                        "questionsPerPage": min(5, remaining_questions),
                        "questionsDeliveredSoFar": total_target_questions,
                        "targetQuestions": total_target_questions,
                        "remainingQuestions": 0
                    },
                    "totalMarks": 0
                }
            
            questions_per_page = min(5, remaining_questions)  # Never exceed remaining questions
            offset = questions_delivered_so_far
            
            print(f"Processing page {page}: delivering {questions_per_page} questions (target total: {total_target_questions}, delivered so far: {questions_delivered_so_far})")
            
            subject_filters = []
            for subject in req.subjects:
                if subject.lower().startswith("math"):
                    subject_filters.append(models.Questions.Subject.ilike("math%"))
                elif subject.lower().startswith("bio"):
                    subject_filters.append(models.Questions.Subject.ilike("bio%"))
                else:
                    subject_filters.append(models.Questions.Subject == subject.lower())

            # frontend_to_backend = {
            #     "Multiple Correct": "mcq",
            #     "single correct": "mcq",
            #     "Single word": "fill in the blanks", #place holder for now
            #     "short answer": "short answer",
            #     "long answer": "long answer",
            #     "fill in the blanks": "fill in the blanks",
            #     "Integer Type": "numerical",
            #     "Numerical answer type": "numerical",
            #     #"matching": "matching",  # in case we have this in frontend
            #     #"true/false": "true_false",  # just in case it's added
            # }


            # req.selectedQuestionTypes = [
            #     frontend_to_backend.get(qtype,qtype)
            #     for qtype in req.selectedQuestionTypes
            # ]
            print(f"Selected question types: {req.selectedQuestionTypes}")
            normalized_topics = [topic.replace("_", " ").lower() for topic in req.selectedTopics]
            req.difficulties = [difficulty.lower() for difficulty in req.difficulties]
            
            # Get user's test history to filter out seen questions
            test_id = [row[0] for row in db.query(models.TestSummary.Test_ID).filter(
                models.TestSummary.User_ID == user.User_ID
            ).all()]
            
            if not test_id:
                seen_question_ids = set()
            else:
                seen_question_ids = set(row[0] for row in db.query(models.User_Tests.Question_ID).filter(
                    models.User_Tests.Test_ID.in_(test_id)
                ).all())
            
            # Fetch questions excluding seen ones, with pagination
            print(f"topics:{normalized_topics}")
            all_questions_query = db.query(models.Questions).filter(
                models.Questions.Grade == request.category[:-2],
                models.Questions.Chapter.in_(normalized_topics), 
                models.Questions.Pattern.in_(req.selectedQuestionTypes),
                or_(*subject_filters),
                models.Questions.Difficulty.in_(req.difficulties),
                ~models.Questions.Question_ID.in_(seen_question_ids)  # Exclude seen questions
            )
            
            # Get total count for pagination metadata
            total_available = all_questions_query.count()
            print(f"Total unseen questions available: {total_available}")
            
            # Apply pagination - always limit to 5 questions per request
            paginated_questions = all_questions_query.offset(offset).limit(questions_per_page).all()
            print(f"Fetched {len(paginated_questions)} existing questions for page {page}")
            
            # If we don't have enough existing questions, generate new ones (but respect the limit)
            questions_needed = min(questions_per_page - len(paginated_questions), remaining_questions - len(paginated_questions))
            generated_questions = []
            
            if questions_needed > 0:
                print(f"Need to generate {questions_needed} additional questions (max: {remaining_questions})")
                extracted_questions = db.query(models.Extracted_Questions).filter(
                    models.Extracted_Questions.Grade == request.category[:-2],
                    models.Extracted_Questions.Chapter.in_(req.selectedTopics), 
                    models.Extracted_Questions.Pattern.in_(req.selectedQuestionTypes),
                    models.Extracted_Questions.Subject.in_(req.subjects),
                    models.Extracted_Questions.Difficulty.in_(req.difficulties)
                ).all()
                
                if len(extracted_questions) == 0:
                    extracted_questions = db.query(models.Extracted_Questions).filter(
                        models.Extracted_Questions.Grade == request.category[:-2],
                        models.Extracted_Questions.Chapter.in_(req.selectedTopics)
                    ).all()
                
                if extracted_questions:
                    generated_questions = generateLLMqs(
                        db, request, extracted_questions, questions_needed, 
                        req.selectedQuestionTypes, req.difficulties
                    )
                    print(f"Generated {len(generated_questions)} new questions using LLM")
            
            # Combine existing and generated questions, but limit to exact requirement
            all_selected_questions = (paginated_questions + generated_questions)[:questions_per_page]
            
            # Fetch MCQ options in bulk

            mcq_ids = [q.Question_ID for q in all_selected_questions if q.Pattern.lower() in ("mcq", "multiple choice questions","multiple correct")]

            options = db.query(models.MCQS_options).filter(models.MCQS_options.Question_ID.in_(mcq_ids)).all()
            options_by_qid = defaultdict(list)
            for opt in options:
                options_by_qid[opt.Question_ID].append({"text": opt.Option_text,"isCorrect": opt.Is_correct})

            # Format question output
            result = []
            for q in all_selected_questions:
                question_data = {
                    "type": q.Pattern.lower(),
                    "question_id": q.Question_ID,
                    "question": q.Question_text,
                    "topic": q.Topic,
                    "difficulty": q.Difficulty,
                    "chapter": q.Chapter,
                }
                if q.Pattern.lower() in ("mcq", "multiple choice questions","multiple correct"):
                    question_data["options"] = options_by_qid.get(q.Question_ID, [])
                else:
                    question_data["answer"] = "Answer here"
                result.append(question_data)
            
            total_marks = sum(q.Marks if q.Marks is not None else 1 for q in all_selected_questions)
            
            # Calculate pagination metadata based on target total questions
            total_pages = (total_target_questions + 4) // 5  # Round up division by 5
            questions_delivered_after_this_page = questions_delivered_so_far + len(all_selected_questions)
            has_next = questions_delivered_after_this_page < total_target_questions
            has_prev = page > 1
            
            print(f"Pagination: page {page}/{total_pages}, delivered: {questions_delivered_after_this_page}/{total_target_questions}")
            
            total_questions = total_target_questions

        else:
            # Handle competitive exams - respect exact question count
            page = req.page or 1
            total_target_questions = req.numQuestions if req.numQuestions and req.numQuestions > 0 else 5
            
            # Calculate questions delivered so far and remaining
            questions_delivered_so_far = (page - 1) * 5
            remaining_questions = total_target_questions - questions_delivered_so_far
            
            if remaining_questions <= 0:
                # No more questions needed
                print(f"All {total_target_questions} competitive exam questions already delivered")
                return {
                    "sampleData": [],
                    "pagination": {
                        "currentPage": page,
                        "totalPages": (total_target_questions + 4) // 5,
                        "hasNext": False,
                        "hasPrev": page > 1,
                        "totalQuestions": total_target_questions,
                        "questionsPerPage": 0,
                        "questionsDeliveredSoFar": total_target_questions,
                        "targetQuestions": total_target_questions,
                        "remainingQuestions": 0
                    },
                    "totalMarks": 0
                }
            
            questions_per_page = min(5, remaining_questions)  # Never exceed remaining questions
            
            print(f"Processing competitive exam page {page}: delivering {questions_per_page} questions (target total: {total_target_questions})")
            
            name = request.category
            subjects = ','.join(subject for subject in req.subjects if subject)
            exam_mapping = {
                "JEE mains": "jee_main",
                "JEE advance": "jee_adv",
                "NEET": "neet",
                "BITSAT": "bitsat",
                "CUET": "cuet", #nothing in fetch script for this exam
                "KCET": "kcet",
            }
            name = exam_mapping.get(name)
            
            if name == "kcet":
                cmd = ["python", "comp_exams/kcet.py"]
            elif name == "jee_adv":
                cmd = ["python", "comp_exams/advanced.py"]
            elif name == "jee_main":
                cmd = ["python", "comp_exams/mains.py"]
            elif name == "bitsat":
                cmd = ["python", "comp_exams/bitsat.py"]
            elif name == "neet":
                cmd = ["python", "comp_exams/neet.py"]
            else:
                print(f"Unknown exam name: {name}. Please use one of: kcet, jee_adv, jee_main, bitsat, neet.")
                return {"sampleData": [], "pagination": {"currentPage": 1, "totalPages": 0, "hasNext": False, "hasPrev": False, "totalQuestions": 0}}

            if subjects:
                cmd.append(subjects)  # pass as CLI argument

            subprocess.run(cmd)
            
            # Open and read the JSON file
            with open('comp_exams/selected_questions.json', 'r') as f:
                all_question_ids = json.load(f)
            print(f"Total competitive exam questions available: {len(all_question_ids)}")
            
            # Apply pagination to question IDs - respect exact question count
            total_questions_available = len(all_question_ids)
            
            # Get current page questions (but limit to remaining questions needed)
            start_idx = questions_delivered_so_far
            end_idx = min(start_idx + questions_per_page, total_questions_available, start_idx + remaining_questions)
            paginated_question_ids = all_question_ids[start_idx:end_idx]
            
            # Calculate pagination metadata
            total_pages = (total_target_questions + 4) // 5  # Round up
            questions_delivered_after_this_page = questions_delivered_so_far + len(paginated_question_ids)
            has_next = questions_delivered_after_this_page < total_target_questions
            has_prev = page > 1
            
            total_questions = total_target_questions
            
            print(f"Fetching {len(paginated_question_ids)} competitive exam questions for page {page} (delivered after: {questions_delivered_after_this_page}/{total_target_questions})")
            
            # Clean up files
            os.remove('comp_exams/selected_questions.json')
            if os.path.exists('comp_exams/missing_topics_log.json'):
                os.remove('comp_exams/missing_topics_log.json')
            
            result = []
            
            # Fetch paginated questions with their IDs
            questions = db.query(models.Comp_Questions).filter(models.Comp_Questions.id.in_(paginated_question_ids)).all()
            mcq_ids = [q.id for q in questions if q.Pattern.lower() in ("mcq", "multiple choice questions")]

            # Fetch all options for these questions in one query
            options = db.query(models.CompMcqOption).filter(models.CompMcqOption.id.in_(mcq_ids)).all()

            # Create a dictionary of options by question ID
            options_by_qid = defaultdict(list)
            for opt in options:
                options_by_qid[opt.id].append({"text": opt.Option_text,"isCorrect": opt.is_correct})
            
            # Build the response in the same format as before
            for q in questions:
                question_data = {
                    "type": q.Pattern.lower(),
                    "question_id": q.id,
                    "question": q.Question_text,
                    "topic": q.Topic,
                    "difficulty": q.Difficulty,
                    "chapter": q.Chapter,
                }
                
                # Include image data if present - properly encode binary data to base64
                if hasattr(q, 'Image_present') and q.Image_present and hasattr(q, 'Image') and q.Image:
                    try:
                        # Convert binary image data to base64 string
                        if isinstance(q.Image, (bytes, bytearray)):
                            image_base64 = base64.b64encode(q.Image).decode('utf-8')
                            question_data["image"] = image_base64
                            question_data["image_present"] = True
                            print(f"🖼️ Question {q.id} includes image data (base64 encoded)")
                        else:
                            print(f"⚠️ Question {q.id} has unexpected image data type: {type(q.Image)}")
                            question_data["image_present"] = False
                    except Exception as e:
                        print(f"❌ Error encoding image for question {q.id}: {e}")
                        question_data["image_present"] = False
                else:
                    question_data["image_present"] = False
                
                if q.Pattern.lower() in ("mcq", "multiple choice questions"):
                    question_data["options"] = options_by_qid.get(q.id, [])
                else:
                    question_data["answer"] = "Answer here"
                    
                result.append(question_data)
            
            total_marks = sum(1 for _ in questions)  # Assuming 1 mark per question for competitive exams

        print(f"Generated Questions Response: {len(result)} questions for page {page}")
        
        # Calculate questions delivered so far (works for both grade and competitive)
        if any(char.isdigit() for char in request.category[:-2]):
            questions_delivered_after_this_page = questions_delivered_so_far + len(result)
        else:
            questions_delivered_after_this_page = questions_delivered_so_far + len(result)
        
        # Prepare pagination metadata
        pagination_info = {
            "currentPage": page,
            "totalPages": total_pages,
            "hasNext": has_next,
            "hasPrev": has_prev,
            "totalQuestions": total_questions,
            "questionsPerPage": len(result),  # Actual questions delivered this page
            "questionsDeliveredSoFar": questions_delivered_after_this_page,
            "targetQuestions": req.numQuestions if req.numQuestions and req.numQuestions > 0 else len(result),
            "remainingQuestions": max(0, total_questions - questions_delivered_after_this_page)
        }
        
        return {
            "sampleData": result,
            "pagination": pagination_info,
            "totalMarks": total_marks
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error creating test: {str(e)}")
    finally:
        
        db.close()
  
    