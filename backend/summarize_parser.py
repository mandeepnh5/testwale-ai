import re
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from gvision import extract_text_from_image
import google.generativeai as genai
from datetime import datetime, timedelta
import os
import json
from dotenv import load_dotenv
load_dotenv()

TRUSTED_DOMAINS = None  
HEADERS = {"User-Agent": "Mozilla/5.0"}
CACHE_FILE = "gemini_cache.json"
CACHE_EXPIRY_DAYS = 7 

GEMINI_API_KEY = os.getenv('GOOGLE_API_KEY')
if not GEMINI_API_KEY:
    raise ValueError("API_KEY environment variable not set.")

genai.configure(api_key=GEMINI_API_KEY)

def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip()

def is_relevant_paragraph(p, question):
    q_keywords = set(re.findall(r'\w+', question.lower()))
    p_keywords = set(re.findall(r'\w+', p.lower()))
    overlap = q_keywords.intersection(p_keywords)
    return len(overlap) / len(q_keywords) > 0.4  # heuristic

def search_question(question, max_results=5):
    with DDGS() as ddgs:
        results = ddgs.text(question, max_results=15)
        if TRUSTED_DOMAINS:
            urls = [r['href'] for r in results if any(domain in r['href'] for domain in TRUSTED_DOMAINS)]
        else:
            urls = [r['href'] for r in results]
    return urls[:max_results]

def extract_answer_from_url(url, question):
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")

        paras = soup.find_all(['p', 'li'])
        candidates = [clean_text(p.get_text()) for p in paras if len(p.get_text()) > 40]

        matches = [p for p in candidates if is_relevant_paragraph(p, question)]
        return matches[:2]  
    except Exception as e:
        return []

def summarize_answers(answer_list):
    flat = [a for sublist in answer_list for a in sublist]
    seen = {}
    for a in flat:
        seen[a] = seen.get(a, 0) + 1
    top_sorted = sorted(seen.items(), key=lambda x: (-x[1], -len(x[0])))
    summary = [s[0] for s in top_sorted[:1]]  
    return "\n".join(summary)

def get_answer(question):
    urls = search_question(question)
    all_answers = []
    for url in urls:
        extracted = extract_answer_from_url(url, question)
        if extracted:
            all_answers.append(extracted)
    if not all_answers:
        return "No answer found on trusted sites."
    return summarize_answers(all_answers)

class SearchEngine:
    def __init__(self):
        self.cache = self.load_cache()
        
    def load_cache(self):
        """Load cached Gemini responses from file"""
        try:
            if os.path.exists(CACHE_FILE):
                with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                    # Clean expired entries
                    current_time = datetime.now()
                    valid_cache = {}
                    for key, value in cache_data.items():
                        cache_time = datetime.fromisoformat(value['timestamp'])
                        if current_time - cache_time < timedelta(days=CACHE_EXPIRY_DAYS):
                            valid_cache[key] = value
                    return valid_cache
        except Exception as e:
            print(f"Warning: Could not load cache: {e}")
        return {}
    
    def save_cache(self):
        """Save cache to file"""
        try:
            with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Warning: Could not save cache: {e}")
    
    def get_cache_key(self, question):
        """Generate a cache key for the question"""
        return re.sub(r'\W+', '_', question.lower().strip())[:100]
    
    
    def query_gemini(self, question):
        """Query Gemini AI with caching"""
        cache_key = self.get_cache_key(question)
        
        # Check cache first
        if cache_key in self.cache:
            print("Found answer in cache!")
            return f"Gemini AI (Cached): {self.cache[cache_key]['answer']}"
        
        # Try different model names in order of preference
        model_names = [
            'gemini-1.5-flash',
            'gemini-1.5-pro', 
            'models/gemini-1.5-flash',
            'models/gemini-1.5-pro',
            'gemini-pro',
            'models/gemini-pro'
        ]
        
        for model_name in model_names:
            try:
                model = genai.GenerativeModel(model_name)
                
                # Simple, general prompt without CBSE restrictions
                prompt = f"""
                You are an educational assistant for CBSE students from Class 1 to 12. 
                Please answer the following question in a way that is:
                1. Appropriate for school students (age 6-18)
                2. Aligned with NCERT/CBSE curriculum
                3. Educational and informative
                4. Simple and easy to understand
                5. Free from inappropriate content
                6. Ends with a useful, appropriate and concept understand enhancing website link for the student. 
                
                If the question is not educational, politely redirect to ask educational questions.
                
                Only reply to the question, do not include any other information.

                avoid provding links in the end

                Question: {question}
                
                Please provide a helpful, educational response:
                
                Question: {question}
                """
                
                response = model.generate_content(prompt)
                
                if response and response.text:
                    # Cache the response
                    self.cache[cache_key] = {
                        'question': question,
                        'answer': response.text,
                        'timestamp': datetime.now().isoformat()
                    }
                    self.save_cache()
                    
                    return f"Gemini AI: {response.text}"
                else:
                    print(f"Model {model_name} - No response generated, trying next...")
                    continue
                    
            except Exception as e:
                print(f"Model {model_name} failed: {str(e)[:100]}..., trying next...")
                continue
        
        return "All Gemini models failed. Please check your API key and try again."
    

