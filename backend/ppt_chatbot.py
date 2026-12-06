from typing import Dict, Optional
from pathlib import Path
import tempfile

from pptx import Presentation
from PyPDF2 import PdfReader

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import SystemMessage, HumanMessage, AIMessage
import google.generativeai as genai
from google.api_core import exceptions as g_exc
import dotenv

# -------------------------------------------------------------------
#                   GeminiContextChat Class
# -------------------------------------------------------------------

class GeminiContextChat:
    def __init__(self, context: str, model_priority: Optional[list[str]] = None):
        if not context.strip():
            raise ValueError("Context string cannot be empty.")
        self.context = context.strip()
        self.history = []
        self.model_priority = model_priority or [
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-1.5-flash-002",
            "gemini-2.5-pro",
            "gemini-2.0-pro-exp",
            "gemini-1.5-pro-latest"
        ]
        self.generation_config = {
            "temperature": 0.7,
            "top_p": 0.8,
            "top_k": 40,
            "max_output_tokens": 2048,
        }
        self.safety_settings = {
            1: 2,  # HARASSMENT
            2: 2,  # HATE_SPEECH
            3: 3,  # SEXUALLY_EXPLICIT
            4: 3   # DANGEROUS_CONTENT
        }

        self._tried_models = []
        self.llm = None
        self._select_model()

    def _select_model(self):
        api_key = dotenv.get_key(dotenv.find_dotenv(), "GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("Google API key missing.")
        genai.configure(api_key=api_key)

        try:
            available = [
                m.name.replace("models/", "")
                for m in genai.list_models()
                if "generateContent" in m.supported_generation_methods
            ]
        except Exception as err:
            raise RuntimeError(f"Model list error: {err}")

        candidates = [name for name in self.model_priority if name in available]
        self._initialize_model(candidates, api_key)

    def _initialize_model(self, candidates, api_key):
        for name in candidates:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model=name,
                    google_api_key=api_key,
                    temperature=self.generation_config["temperature"],
                    top_p=self.generation_config["top_p"],
                    top_k=self.generation_config["top_k"],
                    max_output_tokens=self.generation_config["max_output_tokens"],
                    safety_settings=self.safety_settings,
                    convert_system_message_to_human=False,
                    max_retries=0
                )
                self._tried_models.append(name)
                print(f"[GeminiContextChat] Using model: {name}")
                return
            except Exception as err:
                print(f"[GeminiContextChat] Failed to load model '{name}': {err}")
                self._tried_models.append(name)

        raise RuntimeError("No Gemini model could be initialized.")

    def _build_messages(self, question: str):
        system_prompt = (
            "You are a helpful assistant. Answer ONLY using the information from the slides below.\n"
            "If the answer isn't in the content, say:\n"
            "‘I don’t have enough information to answer that.’\n\n"
            f"Slide Content:\n{self.context}"
        )

        messages = [SystemMessage(content=system_prompt)]
        for q, a in self.history:
            messages.extend([HumanMessage(content=q), AIMessage(content=a)])
        messages.append(HumanMessage(content=question.strip()))
        return messages

    def ask(self, question: str) -> str:
        if not question.strip():
            raise ValueError("Empty question.")

        try:
            response = self.llm.invoke(self._build_messages(question))
            answer = response.content.strip()
        except g_exc.GoogleAPICallError as err:
            raise RuntimeError(f"Gemini API error: {err.message}") from err
        except Exception as err:
            raise RuntimeError(f"Unexpected error: {err}") from err

        self.history.append((question, answer))
        return answer

    def reset_history(self):
        self.history.clear()

# -------------------------------------------------------------------
#                   PPTX Reading Logic
# -------------------------------------------------------------------

def read_pptx_to_string_from_bytes(file_bytes: bytes) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pptx") as tmp:
        tmp.write(file_bytes)
        tmp.flush()
        return read_pptx_to_string(tmp.name)

def read_pptx_to_string(pptx_path: str | Path) -> str:
    prs = Presentation(str(pptx_path))
    slides_text = []

    for idx, slide in enumerate(prs.slides, start=1):
        lines = []
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for paragraph in shape.text_frame.paragraphs:
                texts = [run.text.strip() for run in paragraph.runs if run.text.strip()]
                if texts:
                    lines.append(" ".join(texts))
        if lines:
            slides_text.append(f"Slide {idx}:\n- " + "\n- ".join(lines))

    return "\n\n".join(slides_text)

def read_pdf_from_bytes(file_bytes: bytes) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file_bytes)
        tmp.flush()
        reader = PdfReader(tmp.name)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        print(f"✅ Extracted PDF text: '{text[:100]}'")
        return text.strip()

# -------------------------------------------------------------------
#                   Integration with FastAPI backend
# -------------------------------------------------------------------

# Stores chat instances for each user
user_chats: Dict[str, GeminiContextChat] = {}

async def generate_gemini_response(user_id: str, question: str, file_bytes: bytes, content_type: str) -> str:
    """
    Called by FastAPI WebSocket handler.
    Initializes GeminiContextChat for user if needed.
    """
    if user_id not in user_chats:
        try:
            if content_type == "application/pdf":
                extracted_text = read_pdf_from_bytes(file_bytes)
            else:
                extracted_text = read_pptx_to_string_from_bytes(file_bytes)

            user_chats[user_id] = GeminiContextChat(extracted_text)
            print(f"✅ Gemini context initialized for user {user_id}")
        except Exception as e:
            return f"❌ Failed to read file: {str(e)}"

    try:
        return user_chats[user_id].ask(question)
    except Exception as e:
        return f"⚠️ Gemini error: {str(e)}"