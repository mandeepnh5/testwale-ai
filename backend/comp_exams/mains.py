#!/usr/bin/env python3
"""
mains.py  –  Generate JEE‑Main questions, optionally for only the
             subjects passed on the command line (comma‐separated).

Examples
--------
# full paper
python mains.py

# only Physics
python mains.py physics

# Physics + Chemistry
python mains.py physics,chemistry
"""
import os
import sys
import json
import random
from pathlib import Path
from collections import defaultdict

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# --------------------------------------------------
# 1. Parse CLI – list of requested subjects
# --------------------------------------------------
if len(sys.argv) > 1:
    requested_subjects = [s.strip().lower() for s in sys.argv[1].split(",") if s.strip()]
else:
    requested_subjects = []        # → all subjects

# --------------------------------------------------
# 2. DB connection
# --------------------------------------------------


load_dotenv()


username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
db_name = os.getenv("DB_NAME")
db_host = os.getenv("DB_HOST")
if not (username and password and db_name):
    raise ValueError("DB_USERNAME, DB_PASSWORD, DB_NAME must be set in .env")

engine = create_engine(
    f"postgresql+psycopg2://{username}:{password}@{db_host}/{db_name}"
)

# --------------------------------------------------
# 3. Load pattern file
# --------------------------------------------------
PATTERN_FILE = Path.cwd() / "comp_exams/mains_pattern.json"

with PATTERN_FILE.open(encoding="utf-8") as f:
    mains_cfg = json.load(f)

full_pattern   = mains_cfg["distribution"]
subject_totals = mains_cfg["subjects"]       # e.g. {"Physics":25, ...}

# keep only requested subjects (if any)
if requested_subjects:
    pattern = {s: full_pattern[s] for s in full_pattern
               if s.lower() in requested_subjects}
    subject_totals = {s: subject_totals[s] for s in subject_totals
                      if s.lower() in requested_subjects}
else:
    pattern = full_pattern                   # all subjects

if not pattern:
    raise ValueError("None of the requested subjects are present in the pattern file")

total_required_questions = sum(subject_totals.values())
print(f"→ Building paper for subjects: {', '.join(pattern)} "
      f"({total_required_questions} questions total)")

# --------------------------------------------------
# 4. Fetch question meta from DB
# --------------------------------------------------
query = text("""
    SELECT id,
           LOWER("Subject")  AS subject,
           LOWER(COALESCE("Topic",   '')) AS topic,
           LOWER(COALESCE("Chapter", '')) AS chapter,
           "Image_present" AS image_present,
           "Image" AS image
    FROM "public"."Comp_Questions"
    WHERE "Comp_name" ILIKE 'jee_main%'
""")

with engine.connect() as conn:
    rows = conn.execute(query).fetchall()

questions = []
for r in rows:
    question_data = {
        "id":   r.id,
        "sub":  r.subject,
        "top":  r.topic,
        "chap": r.chapter,
        "image_present": r.image_present or False,
    }
    
    # Include image data if present
    if r.image_present and r.image:
        question_data["image"] = r.image
        print(f"Question {r.id} has image data")
    
    questions.append(question_data)

print(f"→ {len(questions)} total JEE‑Main questions loaded from DB")

# --------------------------------------------------
# 5. Selection loop
# --------------------------------------------------
selected_ids           = []
selected_set           = set()     # fast membership
missing_topics_report  = []

for subject, topics in pattern.items():
    subj_l = subject.lower()
    subject_quota = subject_totals[subject]      # how many Qs in this subject

    for topic_name, tinfo in topics.items():
        needed  = tinfo["count"]
        aliases = [a.lower() for a in tinfo["aliases"]]

        pool = [
            q for q in questions
            if q["sub"] == subj_l
               and any(a == q["top"] or a == q["chap"] for a in aliases)
               and q["id"] not in selected_set
        ]

        if len(pool) < needed:
            missing_topics_report.append({
                "subject":  subject,
                "topic":    topic_name,
                "required": needed,
                "found":    len(pool)
            })
            print(f"⚠  {subject} → {topic_name}: need {needed}, found {len(pool)}")
            
            # Try to compensate with random questions from the same subject
            remaining_needed = needed - len(pool)
            subject_pool = [
                q for q in questions
                if q["sub"] == subj_l and q["id"] not in selected_set
            ]
            
            if len(subject_pool) > 0:
                extra = min(remaining_needed, len(subject_pool))
                selected_extra = random.sample(subject_pool, extra)
                pool.extend(selected_extra)  # Add the extra questions to the pool
                print(f"   Added {extra} questions from the same subject to compensate.")
            
            needed = len(pool)    # we’ll take whatever is available

        chosen = random.sample(pool, needed)
        selected_ids.extend(q["id"] for q in chosen)
        selected_set.update(q["id"] for q in chosen)

    # top‑up to hit the subject quota if still short
    shortfall = subject_quota - sum(
        tinfo["count"] for tinfo in topics.values()
    )

    if shortfall > 0:
        subject_pool = [
            q for q in questions
            if q["sub"] == subj_l and q["id"] not in selected_set
        ]
        extra = min(shortfall, len(subject_pool))
        selected_extra = random.sample(subject_pool, extra)
        selected_ids.extend(q["id"] for q in selected_extra)
        selected_set.update(q["id"] for q in selected_extra)

# Cap to overall requirement (safety)
if len(selected_ids) > total_required_questions:
    selected_ids = random.sample(selected_ids, total_required_questions)

# --------------------------------------------------
# 6. Write outputs
# --------------------------------------------------
with open("comp_exams/selected_questions.json", "w", encoding="utf-8") as f:
    json.dump(selected_ids, f, indent=2)
print(f"\n✅ {len(selected_ids)} question IDs saved to selected_questions.json")

if missing_topics_report:
    with open("comp_exams/missing_topics_log.json", "w", encoding="utf-8") as f:
        json.dump(missing_topics_report, f, indent=2)
    print(f"⚠  {len(missing_topics_report)} topics under‑supplied; see missing_topics_log.json")
