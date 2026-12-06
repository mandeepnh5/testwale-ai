import google.generativeai as genai
import numpy as np
import os
from sqlalchemy import create_engine, text
import dotenv

dotenv.load_dotenv()
username = os.getenv("DB_NAME")
password = os.getenv("DB_PASSWORD")
name = os.getenv("DB_NAME")
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")  

if not username or not password or not name:
    raise ValueError("Database credentials are not set in the .env file.")

db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT", "5432")

engine = create_engine(f"postgresql+psycopg2://{username}:{password}@{db_host}:{db_port}/{name}")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash-latest')


def validate_with_gemini(user_text, reference_text):
    prompt = f"""You are an evaluator for student answers. Given the following expected answer:
                "{reference_text}"

                Evaluate the student's answer:
                "{user_text}"

                Reply only with a value between 0 and 1 based on the answer"."""
    
    try:
        response = model.generate_content(prompt)
        content = response.text.strip()
        score = float(content)
        if 0 <= score <= 1:
            return score
        else:
            return 0.0
    except Exception as e:
        print("Gemini error:", e)
        return "Invalid"

def main(answer, expected_answer):

    
    gemini_validation = validate_with_gemini(answer, expected_answer)
    print(f"Gemini Validation: {gemini_validation}")

    final = gemini_validation
    return final
