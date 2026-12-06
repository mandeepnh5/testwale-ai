import os
import random
import sys
import json
from sqlalchemy import create_engine, text

from dotenv import load_dotenv
load_dotenv()
username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
db_name = os.getenv("DB_NAME")
db_host = os.getenv("DB_HOST")

if not username or not password or not db_name:
    raise ValueError("Missing DB credentials. Check .env file for DB_USERNAME, DB_PASSWORD, DB_NAME.")

engine = create_engine(f"postgresql+psycopg2://{username}:{password}@{db_host}/{db_name}")

CWD = os.getcwd()
PATTERN_FILE = os.path.join(CWD, "comp_exams/neet_pattern.json")
OUTPUT_FILE = os.path.join(CWD, "comp_exams/selected_questions.json")
MISSING_LOG_FILE = "comp_exams/missing_topics_log.json"
COMPETITION_FILTER = "NEET%"

# Parse CLI for subjects (optional)
if len(sys.argv) > 1:
    requested_subjects = [s.strip().lower() for s in sys.argv[1].split(",") if s.strip()]
else:
    requested_subjects = []

try:
    with open(PATTERN_FILE, "r", encoding="utf-8") as f:
        exam_config = json.load(f)
        pattern = exam_config["distribution"]
        subject_totals = exam_config["subjects"]
    print(f"Loaded paper pattern from {PATTERN_FILE}")
except Exception as e:
    raise FileNotFoundError(f"Failed to load pattern file: {e}")

# Filter pattern and subject_totals if subjects are specified
if requested_subjects:
    pattern = {s: pattern[s] for s in pattern if s.lower() in requested_subjects}
    subject_totals = {s: subject_totals[s] for s in subject_totals if s.lower() in requested_subjects}

if not pattern:
    raise ValueError("None of the requested subjects are present in the pattern file")

total_required_questions = sum(subject_totals.values())

query = text("""
    SELECT id, "Subject", "Topic", "Chapter", "Image_present", "Image"
    FROM "public"."Comp_Questions"
    WHERE "Comp_name" ILIKE :comp_filter
""")

with engine.connect() as conn:
    result = conn.execute(query, {"comp_filter": COMPETITION_FILTER})
    rows = result.fetchall()

questions = []
for row in rows:
    question_data = {
        "id": row.id,
        "subject": (row.Subject or '').strip().lower(),
        "topic": (row.Topic or '').strip().lower(),
        "chapter": (row.Chapter or '').strip().lower(),
        "image_present": row.Image_present or False,
    }
    
    # Include image data if present
    if row.Image_present and row.Image:
        question_data["image"] = row.Image
        print(f"Question {row.id} has image data")
    
    questions.append(question_data)

print(f"Fetched {len(questions)} questions from database")

selected_ids = []
selected_set = set()
missing_topics = []

for subject, topics in pattern.items():
    subj_l = subject.lower()
    subject_quota = subject_totals[subject]

    for topic_name, topic_info in topics.items():
        required_count = topic_info["count"]
        aliases = [alias.lower() for alias in topic_info.get("aliases", [topic_name])]

        matches = [
            q for q in questions
            if q["subject"] == subj_l and any(alias == q["topic"] or alias == q["chapter"] for alias in aliases) and q["id"] not in selected_set
        ]

        if len(matches) < required_count:
            missing_topics.append({
                "subject": subject,
                "topic": topic_name,
                "required": required_count,
                "found": len(matches),
                "matched_ids": [q["id"] for q in matches]
            })
            print(f"Not enough questions for {subject} > {topic_name}. Needed {required_count}, found {len(matches)}.")

            remaining_needed = required_count - len(matches)
            subject_pool = [
                q for q in questions
                if q["subject"] == subj_l and q["id"] not in selected_set
            ]

            if len(subject_pool) > 0:
                extra = min(remaining_needed, len(subject_pool))
                selected_extra = random.sample(subject_pool, extra)
                matches.extend(selected_extra)
                print(f"   Added {extra} questions from the same subject to compensate.")

            required_count = len(matches)

        if len(matches) > 0:
            selected = random.sample(matches, min(required_count, len(matches)))
            selected_ids.extend([q["id"] for q in selected])
            selected_set.update([q["id"] for q in selected])

    # Top-up to hit the subject quota if still short
    shortfall = subject_quota - len([id for id in selected_ids if any(q["subject"] == subj_l and q["id"] == id for q in questions)])
    if shortfall > 0:
        subject_pool = [
            q for q in questions
            if q["subject"] == subj_l and q["id"] not in selected_set
        ]
        extra = min(shortfall, len(subject_pool))
        if extra > 0:
            selected_extra = random.sample(subject_pool, extra)
            selected_ids.extend([q["id"] for q in selected_extra])
            selected_set.update([q["id"] for q in selected_extra])

# Cap to overall requirement (safety)
if len(selected_ids) > total_required_questions:
    selected_ids = random.sample(selected_ids, total_required_questions)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(selected_ids, f, indent=2)
print(f"\n✅ {len(selected_ids)} question IDs saved to {OUTPUT_FILE}")

if missing_topics:
    with open(MISSING_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(missing_topics, f, indent=2)
    print(f"⚠  {len(missing_topics)} topics under‑supplied; see {MISSING_LOG_FILE}")