"""
Question generation utilities for Genstrive backend.

This module provides functions to generate new questions using an LLM (Gemini processor),
and to store generated questions and their options in the database.
"""
import json
import tempfile
import os
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
import models
from typing import List, Dict, Any
from dotenv import load_dotenv
import random
from collections import defaultdict
load_dotenv()

def generateLLMqs(db: Session, request, selected_questions, no_of_questions_to_generate,selectedQuestionTypes,selectedDifficulties):
    
    """
    Generate new questions using the existing Gemini script and store in database

    Args:
        db (Session): SQLAlchemy database session.
        request: Request object containing category and other info.
        selected_questions (list): List of selected question objects.
        no_of_questions_to_generate (int): Number of questions to generate.
        selectedQuestionTypes (list): Types of questions to generate.
        selectedDifficulties (list): List of difficulties to consider.

    Returns:
        list: Stored SQLAlchemy question objects
    """
    
    if no_of_questions_to_generate <= 0:
        return
    # Group questions by subject and chapter (grade is same for all)
    grouped_questions = defaultdict(lambda: defaultdict(list))
    grade = None  # Will store the common grade
    
    for q in selected_questions:
        if grade is None:
            grade = q.Grade  # Set grade from first question
        
        subject = q.Subject
        chapter = q.Chapter
        
        sample_data = { 
            "question": q.Question_text, 
            "subject": q.Subject, 
            "chapter": q.Chapter, 
            "topic": q.Topic, 
            "grade": q.Grade, 
            "difficulty": q.Difficulty 
        } 
        grouped_questions[subject][chapter].append(sample_data)
    
    # Create base temporary directory
    base_temp_dir = tempfile.mkdtemp(prefix="educational_content_")
    created_files = []    
    # Create files for each subject/chapter combination
    for subject, chapters in grouped_questions.items():
        for chapter, questions in chapters.items():
            
            # Create directory structure: .../ClassName/SubjectName/
            dir_path = Path(base_temp_dir) / grade / subject
            dir_path.mkdir(parents=True, exist_ok=True)
            
            # Create file: chapter.json
            file_path = dir_path / f"{chapter}.json"
            
            # Write questions data to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(questions, f, indent=2, ensure_ascii=False)
            
            created_files.append(str(file_path))
            print(f"Created file: {file_path}")
    
    try:
        # Import and use the existing Gemini processor
        from gemini_processor import OptimizedGeminiQuestionProcessor  # Adjust import path
        
        # Initialize processor with API key
        api_key = os.getenv("API_KEY")
        processor = OptimizedGeminiQuestionProcessor(api_key, max_workers=3)
        
        # Process the temporary file
        results = processor.process_input(base_temp_dir,selectedQuestionTypes,selectedDifficulties,no_of_questions_to_generate)
        
        # Extract generated questions
        generated_questions = []
        for file_path, questions_list in results.items():
            generated_questions.extend(questions_list)
        random.shuffle(generated_questions)
        generated_questions = generated_questions[:no_of_questions_to_generate]  # Limit to requested number
        # Store generated questions in database
        return store_generated_questions_in_db(db, generated_questions, request)
        
    finally:
        # Clean up temporary file
        import shutil
        if os.path.exists(base_temp_dir):
            shutil.rmtree(base_temp_dir)

def store_generated_questions_in_db(db: Session, generated_questions: List[Dict], request):
    
    """
    Store generated questions and their options in the database.

    Args:
        db (Session): SQLAlchemy database session.
        generated_questions (list): List of question dictionaries.
        request: Request object containing category and other info.

    Returns:
        list: Stored SQLAlchemy question objects.
    """
    stored_questions = [] #store the questions that are relevant 
    from sqlalchemy import text

    # # Adjust the sequence to the correct value
    # db.execute(text("""
    #     SELECT setval(
    #         pg_get_serial_sequence('"Questions"', 'Question_ID'),
    #         COALESCE(MAX("Question_ID"), 1)
    #     ) FROM "Questions";
    # """))
    # db.commit()
    for question_data in generated_questions:
        # Create new question record
        new_question = models.Questions(
            Grade=request.category[:-2],  # Use from generated data or request
            Subject=question_data.get('subject').lower(),
            Chapter=question_data.get('chapter').lower(), 
            Topic=question_data.get('Subtopic').lower(),
            Question_text=question_data.get('question', ''),
            Pattern=question_data.get('typeofquestion').lower(),
            Source='LLM_Generated',
            Created_at=datetime.now(),
            Created_by='System',
            Difficulty=question_data.get('difficulty', 'Medium').lower(),
            Marks=get_marks_by_difficulty(question_data.get('difficulty', 'Medium'))
        )
        
        # Add question to database and flush to get the ID
        db.add(new_question)
        db.flush()  # This assigns the Question_ID
        
        # Store MCQ options if present
        if (question_data.get('typeofquestion') == 'MCQ' or question_data.get('typeofquestion') == 'Multiple Correct') and question_data.get('options'):
            store_mcq_options(db, new_question.Question_ID, question_data)
        elif question_data.get('typeofquestion') == "Short Answer" or question_data.get('typeofquestion') == "Long Answer" or question_data.get('typeofquestion') == "Fill in the blanks" or question_data.get('typeofquestion') == "Single Word" or question_data.get('typeofquestion') == "Numerical Type" or question_data.get('typeofquestion') == "Integer Type":
            store_short_long_answers(db,new_question.Question_ID, question_data)
        stored_questions.append(new_question) 
    
    # Commit all changes
    db.commit()
    return stored_questions
def store_short_long_answers(db:Session,question_id:int,question_data:Dict):
    """
    Store short or long answer details for a question in the database.

    Args:
        db (Session): SQLAlchemy database session.
        question_id (int): ID of the question.
        question_data (dict): Data containing the answer and keywords.
    """
    answer=question_data.get('answer','')
    keywords=question_data.get('answer_key_words',[])
    storedanswers=models.Short_Long_Answers(
        Question_ID=question_id,
        Answer=answer.strip(),
        Keywords=keywords
    )
    db.add(storedanswers)

def store_mcq_options(db: Session, question_id: int, question_data: Dict):
    """
    Store MCQ or Multiple Correct options for a question.

    Args:
        db (Session): SQLAlchemy database session.
        question_id (int): ID of the question.
        question_data (dict): Data containing the options and answer.
    """
    options = question_data.get('options', [])
    answer_raw = question_data.get('answer', '')

    # Normalize and extract correct option letters (A, B, C, ...) from answer string
    correct_option_letters = set()
    if isinstance(answer_raw, str):
        answer_parts = [part.strip() for part in answer_raw.split(';')]
        for part in answer_parts:
            if len(part) > 1 and part[1] == '.' and part[0].upper() in ['A', 'B', 'C', 'D']:
                correct_option_letters.add(part[0].upper())

    # Option labels mapping
    option_labels = ['A', 'B', 'C', 'D']

    for i, option_text in enumerate(options[:4]):  # Ensure max 4 options
        if i < len(option_labels):
            option_label = option_labels[i]
            is_correct = option_label in correct_option_letters

            mcq_option = models.MCQS_options(
                Question_ID=question_id,
                Option_label=option_label,
                Option_text=option_text.strip(),
                Is_correct=is_correct
            )
            db.add(mcq_option)


def get_marks_by_difficulty(difficulty: str) -> int:
    """
    Assign marks based on difficulty level
    Args:
        difficulty (str): The difficulty level ("Easy", "Medium", "Hard").

    Returns:
        int: The number of marks for the given difficulty.
    """
    difficulty_marks = {
        'Easy': 1,
        'Medium': 2, 
        'Hard': 3
    }
    return difficulty_marks.get(difficulty, 2)  # Default to 2 marks