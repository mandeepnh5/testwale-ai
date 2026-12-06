import os
import json
import random
import sys
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()


username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
db_name = os.getenv("DB_NAME")
db_host = os.getenv("DB_HOST")

# Optional subject list from CLI args
if len(sys.argv) > 1:
    requested_subjects = [s.strip().lower() for s in sys.argv[1].split(",")]
else:
    requested_subjects = []


if not username or not password or not db_name:
    raise ValueError("Check your .env file: DB_USERNAME, DB_PASSWORD, and DB_NAME must be set.")

engine = create_engine(f"postgresql+psycopg2://{username}:{password}@{db_host}/{db_name}")

# Load pattern
with open("comp_exams/advanced_pattern.json", "r", encoding="utf-8") as f:
    full_pattern = json.load(f)

# Filter based on subject CLI input
if requested_subjects:
    pattern = {subject: topics for subject, topics in full_pattern.items()
               if subject.lower() in requested_subjects}
else:
    pattern = full_pattern

# Fetch questions with image data
query = text("""
    SELECT id, "Subject", "Topic", "Chapter", "Image_present", "Image"
    FROM "public"."Comp_Questions"
    WHERE "Comp_name" LIKE 'jee_adv_%'
""")

with engine.connect() as conn:
    result = conn.execute(query)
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

selected_ids = []
missing_topics = []

for subject, topics in pattern.items():
    for topic, count in topics.items():
        if count <= 0:
            continue

        subject_lower = subject.lower()
        topic_lower = topic.lower()

        matching = [q for q in questions if q["subject"] == subject_lower and (
            topic_lower in q["topic"] or topic_lower in q["chapter"])]

        if len(matching) < count:
            print(f"Not enough questions for {subject} > {topic}. Needed {count}, found {len(matching)}.")
            missing_topics.append({
                "subject": subject,
                "topic": topic,
                "required": count,
                "found": len(matching)
            })
            continue

        selected = random.sample(matching, count)
        selected_ids.extend([q["id"] for q in selected])

# Save results
with open("comp_exams/selected_questions.json", "w", encoding="utf-8") as f:
    json.dump(selected_ids, f, indent=2)

if missing_topics:
    with open("comp_exams/missing_topics_log.json", "w", encoding="utf-8") as f:
        json.dump(missing_topics, f, indent=2)
    print(f"\n{len(missing_topics)} topics were underrepresented. See 'missing_topics_log.json'.")

print(f"\nTotal questions selected: {len(selected_ids)}")
print("Selected question IDs saved to 'selected_questions.json'")
