import os
import json
import sys
from sqlalchemy import create_engine, text
import random
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv()


username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
db_name = os.getenv("DB_NAME")
db_host = os.getenv("DB_HOST")
if not username or not password or not db_name:
    raise ValueError("Database credentials are not set in the .env file.")

# Connect to PostgreSQL
engine = create_engine(f"postgresql+psycopg2://{username}:{password}@{db_host}/{db_name}")

# Constants
PAPER_PATTERN_FILE = "comp_exams/bitsat_pattern.json"
COMPETITION_NAME = "bitsat"
MOCK_TEST_OUTPUT_FILE = "comp_exams/selected_questions.json"

def load_paper_pattern(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            pattern = json.load(f)
        return pattern
    except Exception as e:
        print(f" Error loading pattern: {e}")
        return None

def get_questions_from_db(comp_name):
    data = defaultdict(lambda: defaultdict(list))
    try:
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT "id", "Subject", "Topic", "Image_present", "Image"
                FROM "public"."Comp_Questions"
                WHERE "Comp_name" ILIKE :comp;
            """), {"comp": comp_name}).fetchall()

            for qid, subject, topic, image_present, image in result:
                question_data = {
                    "id": qid,
                    "image_present": image_present or False
                }
                
                # Include image data if present
                if image_present and image:
                    question_data["image"] = image
                    print(f"Question {qid} has image data")
                
                data[subject.upper()][topic.upper()].append(question_data)
        return data
    except Exception as e:
        print(f"DB Error: {e}")
        return None

def generate_subject_questions(questions_data, subject, pattern):
    selected = []
    used = set()

    subj = subject.upper()
    if subj not in pattern:
        print(f"Subject '{subject}' not found in pattern.")
        return []

    topics = pattern[subj]
    for topic, count in topics.items():
        top = topic.upper()
        if count <= 0:
            continue

        pool = [qid for qid in questions_data.get(subj, {}).get(top, []) if qid not in used]
        random.shuffle(pool)

        chosen = pool[:count]
        selected.extend(chosen)
        used.update(chosen)

        # Fill from subject-level pool if topic lacks enough
        if len(chosen) < count:
            remaining = count - len(chosen)
            subject_pool = [
                qid for topic_qids in questions_data.get(subj, {}).values()
                for qid in topic_qids if qid not in used
            ]
            random.shuffle(subject_pool)
            fill_ins = subject_pool[:remaining]
            selected.extend(fill_ins)
            used.update(fill_ins)
            print(f"Compensated {remaining} from {subj} for topic {top}.")

    return selected

def save_to_json(data, path):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        print(f"Saved {len(data)} question IDs to {path}")
    except Exception as e:
        print(f"Error saving file: {e}")

def preview_sample(selected_ids, count=5):
    print("\nSample Questions:")
    with engine.connect() as conn:
        for qid in selected_ids[:count]:
            res = conn.execute(text("""
                SELECT "Question_text", "Subject", "Topic", "Difficulty", "Pattern"
                FROM "public"."Comp_Questions"
                WHERE id = :qid
            """), {"qid": qid}).fetchone()

            if res:
                print(f"\nID: {qid}")
                print(f"  Subject: {res.Subject}")
                print(f"  Topic: {res.Topic}")
                print(f"  Question: {res.Question_text[:100]}...")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        subject_names=["MATHEMATICS", "PHYSICS", "CHEMISTRY","ENGLISH","LOGICAL REASONING"]
    else:
        subject_names = [s.strip().upper() for s in sys.argv[1].split(",") if s.strip()]

    print(f" Loading pattern for subjects: {', '.join(subject_names)}")
    pattern = load_paper_pattern(PAPER_PATTERN_FILE)
    if not pattern:
        exit()

    print(" Fetching DB data...")
    questions_data = get_questions_from_db(COMPETITION_NAME)
    if not questions_data:
        exit()

    all_selected = []
    for subject_name in subject_names:
        if subject_name not in pattern:
            print(f"Subject '{subject_name}' not found in pattern. Skipping.")
            continue
        print(f" Generating questions for: {subject_name}")
        subject_questions = generate_subject_questions(questions_data, subject_name, pattern)
        all_selected.extend(subject_questions)

    all_selected = list(dict.fromkeys(all_selected))

    save_to_json(all_selected, MOCK_TEST_OUTPUT_FILE)
    preview_sample(all_selected)
