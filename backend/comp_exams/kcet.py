import json
import random
import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from collections import defaultdict

load_dotenv()

class QuesExtracter:
    DEFAULT_CONFIG_FILE = "comp_exams/EXAMNAME_pattern.json"

    def __init__(self, exam="kcet", requested_subjects=None):
        self.exam_name = exam.lower()
        self.engine = None
        self.df = None
        self.exam_config = None
        self.selected_ids = []
        self.selected_set = set()
        self.missing_topics_report = []
        self.requested_subjects = requested_subjects

        self.load_config()
        self.filter_subjects()  # <-- Add this
        self.connect_db()
        self.download_all()

    def filter_subjects(self):
        if self.requested_subjects:
            # Filter distribution and subjects to only requested
            dist = self.exam_config["distribution"]
            subs = self.exam_config["subjects"]
            filtered_dist = {s: dist[s] for s in dist if s.lower() in self.requested_subjects}
            filtered_subs = {s: subs[s] for s in subs if s.lower() in self.requested_subjects}
            self.exam_config["distribution"] = filtered_dist
            self.exam_config["subjects"] = filtered_subs

    def connect_db(self):
        username = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        name = os.getenv("DB_NAME")
        db_host = os.getenv("DB_HOST")
        if not username or not password or not name:
            raise ValueError("Missing DB credentials in .env")
        self.engine = create_engine(f"postgresql+psycopg2://{username}:{password}@{db_host}/{name}")

    def load_config(self, file=None):
        if not file:
            file = QuesExtracter.DEFAULT_CONFIG_FILE.replace("EXAMNAME", self.exam_name)
        with open(file, "r") as f:
            self.exam_config = json.load(f)[0]

    def download_all(self):
        with self.engine.connect() as conn:
            self.df = pd.read_sql(text(f"""
                SELECT id, "Comp_name", "Subject", "Chapter", "Topic",
                    "Question_text", "Difficulty", "Pattern", "Image_present"
                FROM "public"."Comp_Questions"
                WHERE "Comp_name" ILIKE '%{self.exam_name}%';
            """), conn)

    def intelligent_ids(self):
        if not self.exam_config:
            print("Exam configuration not loaded. Exiting.")
            return []

        total_questions = self.exam_config["total_questions"]
        self.selected_ids = []
        self.selected_set = set()
        self.missing_topics_report = []

        for subject, topics in self.exam_config["distribution"].items():
            subject_df = self.df[self.df["Subject"].str.lower() == subject.lower()]
            subject_quota = self.exam_config["subjects"][subject]

            for topic_name, tinfo in topics.items():
                if "count" not in tinfo:
                    print(f"Warning: 'count' key missing for topic '{topic_name}' in subject '{subject}'. Skipping topic.")
                    continue

                needed = tinfo["count"]
                aliases = [a.lower() for a in tinfo["aliases"]]

                pool = subject_df[subject_df["Chapter"].str.lower().isin(aliases) | subject_df["Topic"].str.lower().isin(aliases)]
                pool = [q_id for q_id in pool["id"].tolist() if q_id not in self.selected_set]
                
                if len(pool) < needed:
                    self.missing_topics_report.append({
                        "subject": subject,
                        "topic": topic_name,
                        "required": needed,
                        "found": len(pool)
                    })
                    print(f"⚠  {subject} → {topic_name}: need {needed}, found {len(pool)}")

                    remaining_needed = needed - len(pool)
                    subject_pool = [
                        q_id for q_id in subject_df["id"].tolist() if q_id not in self.selected_set
                    ]

                    if len(subject_pool) > 0:
                        extra = min(remaining_needed, len(subject_pool))
                        selected_extra = random.sample(subject_pool, extra)
                        pool.extend(selected_extra)
                        print(f"   Added {extra} questions from the same subject to compensate.")

                    needed = len(pool)

                if len(pool) > 0:
                    chosen = random.sample(pool, min(needed, len(pool)))
                    self.selected_ids.extend(chosen)
                    self.selected_set.update(chosen)

            shortfall = subject_quota - len([id for id in self.selected_ids if self.df[self.df["id"] == id]["Subject"].str.lower().iloc[0] == subject.lower()])

            if shortfall > 0:
                subject_pool = [
                    q_id for q_id in subject_df["id"].tolist() if q_id not in self.selected_set
                ]
                extra = min(shortfall, len(subject_pool))
                if extra > 0:
                    selected_extra = random.sample(subject_pool, extra)
                    self.selected_ids.extend(selected_extra)
                    self.selected_set.update(selected_extra)

        if len(self.selected_ids) > total_questions:
            self.selected_ids = random.sample(self.selected_ids, total_questions)

        return self.selected_ids

if __name__ == "__main__":
    # Parse CLI for subjects
    if len(sys.argv) > 1:
        requested_subjects = [s.strip().lower() for s in sys.argv[1].split(",") if s.strip()]
    else:
        requested_subjects = []

    handler = QuesExtracter(exam="kcet", requested_subjects=requested_subjects)

    selected_questions = handler.intelligent_ids()
    print(selected_questions)

    with open("comp_exams/selected_questions.json", "w") as f:
        json.dump(selected_questions, f, indent=2)

    print(f"✅ Paper generated with {len(selected_questions)} questions.")

