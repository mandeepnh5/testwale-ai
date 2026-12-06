from fastapi import APIRouter, HTTPException, Depends, Request, status
from pydantic import BaseModel
from typing import Optional
from gvision import extract_text_from_image
from summarize_parser import get_answer, SearchEngine
import firebase_admin
from firebase_admin import auth as firebase_auth, credentials
import base64
import re

# Initialize Firebase app
if not firebase_admin._apps:
    cred = credentials.Certificate("./firebase-adminsdk.json")
    firebase_admin.initialize_app(cred)

async def get_firebase_uid(request: Request) -> str:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid token")

    token = auth_header.split(" ")[1]
    print(f"Token received: {token}")
    try:
        print("Verifying Firebase token...")
        decoded_token = firebase_auth.verify_id_token(token)
        print(f"Decoded token: {decoded_token}")
        return decoded_token["uid"]
    except Exception as e:
        print(f"Firebase token verification failed: {e}")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Firebase token")

router = APIRouter()

class Doubt(BaseModel):
    image: Optional[str] = None
    text: Optional[str] = None

@router.post("/doubt")
async def doubt(request_obj: Request, uid: str = Depends(get_firebase_uid)):
    print("🔍 Processing doubt request...")

    body = await request_obj.json()
    print("📦 Raw Body:", body)

    image = body.get("image")
    text = body.get("text")

    print(f"📷 Image type: {type(image)}")
    print(f"📷 Image provided: {bool(image)}")
    print(f"📝 Text type: {type(text)}")
    print(f"📝 Text provided: {bool(text)}")

    question = text or ""

    if image:
        print("🖼️ Extracting text from image...")
        try:
            if image.startswith("data:image"):
                image = re.sub("^data:image/.+;base64,", "", image)
            question = extract_text_from_image(image)
            print(f"📄 Text extracted from image: '{question}'")
        except Exception as e:
            print(f"❌ Image text extraction failed: {e}")
            question = ""

    if not question or question.strip() == "":
        print("❌ No valid question found")
        return "Please provide a valid question or image with text."

    print(f"❓ Final question to process: '{question}'")

    try:
        print("🔍 Attempting primary answer retrieval...")
        ans = get_answer(question)
        if ans:
            print("✅ Got answer from primary source")
            return ans
    except Exception as e:
        print(f"⚠️ Primary answer retrieval failed: {e}")

    print("🤖 Falling back to Gemini AI...")
    try:
        searchengine = SearchEngine()
        ans = searchengine.query_gemini(question)
        print(f"🤖 Gemini response: {ans}")
        return ans if ans else "Sorry, I couldn't generate an answer for your question."
    except Exception as e:
        print(f"❌ Gemini also failed: {e}")
        return "Sorry, I'm unable to process your question at the moment. Please try again later."
