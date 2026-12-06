# Library imports
import google.generativeai as genai
import json, os, re, time
from typing import Dict, List, Optional
from pathlib import Path
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from dotenv import load_dotenv
import random

# Load environment variables from .env file
load_dotenv()

# import asyncio # asyncio is not directly used, can be removed if not planning async features

class OptimizedGeminiQuestionProcessor:
    def __init__(self, api_key: str, max_workers: int = 5):
        """
        Initialize the Optimized Gemini Question Processor
        Args:
            api_key (str): Your Google AI API key
            max_workers (int): Number of concurrent workers for processing subtopics within a file
        """
        # Use the provided api_key directly, no need to read from env again here
        genai.configure(api_key=api_key)
        
        self.generation_config = genai.types.GenerationConfig(
            temperature=0.7,
            top_p=0.8,
            top_k=40,
            max_output_tokens=2048, # Keep this, but reducing questions per call is primary fix
        )
        
        self.safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"}
        ]
        
        self.model = self._initialize_fastest_model()
        self.api_key = api_key
        self.max_workers = max_workers
        self.processed_count = 0 # Tracks successfully formatted questions from API
        self.failed_subtopic_generations = 0 # Tracks failures in generate_questions_for_subtopic
        self._lock = threading.Lock()
    
    def _initialize_fastest_model(self):
        """Initialize the fastest available Gemini model"""
        model_priority = [
            'gemini-1.5-flash-latest', # Use -latest for auto-updates
            'gemini-1.5-flash-001', 
            'gemini-1.5-pro-latest',
            'gemini-pro'
        ]
        
        try:
            #checking for generation models
            available_models = [m.name for m in genai.list_models() 
                             if 'generateContent' in m.supported_generation_methods]
            
            for model_name_prefix in model_priority:
                full_names = [m for m in available_models if model_name_prefix in m]
                if full_names:
                    # Prefer the shortest name if multiple matches, often the base model name
                    chosen_model_name = min(full_names, key=len) 
                    model = genai.GenerativeModel(
                        chosen_model_name,
                        generation_config=self.generation_config,
                        safety_settings=self.safety_settings
                    )
                    print(f"Using model: {chosen_model_name}")
                    return model
            
            if available_models:
                chosen_model_name = available_models[0]
                model = genai.GenerativeModel(
                    chosen_model_name,
                    generation_config=self.generation_config,
                    safety_settings=self.safety_settings
                )
                print(f"Using fallback model: {chosen_model_name}")
                return model
            else:
                raise Exception("No suitable models found with 'generateContent' support.")
                
        except Exception as e:
            raise Exception(f"Failed to initialize Gemini model: {e}")
    
    def update_generation_config(self, **kwargs):
        """
        Update generation configuration parameters and reinitialize model
        Args:
            **kwargs: Generation config parameters to update
        """
        current_config = self.generation_config.to_dict()
        for key, value in kwargs.items():
            if key in current_config:
                current_config[key] = value
        
        self.generation_config = genai.types.GenerationConfig(**current_config)
        
        # Reinitialize model with new config
        # Store current model name to re-initialize the same one if possible
        current_model_name = self.model.model_name if self.model else None
        try:
            if current_model_name:
                 self.model = genai.GenerativeModel(
                        current_model_name,
                        generation_config=self.generation_config,
                        safety_settings=self.safety_settings
                    )
                 print(f"Re-initialized model {current_model_name} with updated generation configuration.")
            # Fallback if model wasn't set or name unknown
            else: 
                self.model = self._initialize_fastest_model()
            print("Generation configuration updated.")
        except Exception as e:
             print(f"Failed to re-initialize model with new config: {e}. Using previous model setup or re-initializing.")
             self.model = self._initialize_fastest_model() # Attempt full re-init
    
    def _send_request_with_retry(self, prompt: str, max_retries: int = 3) -> str: # Increased default retries
        """Send request with retry logic."""
        last_exception = None
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config=self.generation_config,
                    safety_settings=self.safety_settings
                )
                if response.text:
                    return response.text.strip()
                else:
                    block_reason_message = ""
                    if response.prompt_feedback and response.prompt_feedback.block_reason:
                        block_reason_message = f"Content blocked due to: {response.prompt_feedback.block_reason.name}."
                        # Log safety ratings if needed for debugging:
                        # for rating in response.prompt_feedback.safety_ratings:
                        #     print(f"DEBUG: Safety Rating: {rating.category}, {rating.probability}")
                    raise Exception(f"Empty response from API. {block_reason_message}".strip())
            except Exception as e:
                last_exception = e
                # print(f"DEBUG: API call attempt {attempt + 1}/{max_retries} failed: {e}") 
                if attempt < max_retries - 1:
                    time.sleep(0.5 + attempt * 0.5)  # Slightly increasing delay
                    continue
                else:
                    # Raise the last exception to be caught by the caller
                    # This provides more context than returning an error string here
                    raise Exception(f"API request failed after {max_retries} attempts: {last_exception}") from last_exception
        # This part should ideally not be reached if max_retries > 0
        if last_exception:
             raise Exception(f"API request failed after {max_retries} retries. Last error: {last_exception}") from last_exception
        raise Exception(f"API request failed after {max_retries} retries, but no exception was caught.")


    def extract_file_context(self, file_path: str) -> Dict[str, str]:
        """Quickly extract context from file path"""
        path_obj = Path(file_path)
        path_parts = path_obj.parts
        
        class_name = "UnknownClass"
        subject_name = "UnknownSubject" 
        chapter_name = path_obj.stem # Filename without extension
        
        # This can be customized based on typical directory structures
        try:
            if len(path_parts) > 2: # Assuming structure like .../ClassName/SubjectName/chapter.json
                subject_name_part = path_parts[-2]
                class_name_part = path_parts[-3]
                
                # Basic cleaning: replace underscores/hyphens with spaces, capitalize
                subject_name = re.sub(r'[_-]', ' ', subject_name_part).title()
                class_name = re.sub(r'[_-]', ' ', class_name_part).title()
                
                # If a part is just digits, it might be a class number like "10"
                if class_name_part.isdigit():
                    class_name = str(class_name_part)
                if subject_name_part.isdigit(): # Less likely for subject, but possible
                    subject_name = f"Subject {subject_name_part}"

            elif len(path_parts) > 1: # E.g. .../SubjectName/chapter.json
                subject_name_part = path_parts[-2]
                subject_name = re.sub(r'[_-]', ' ', subject_name_part).title()
        except IndexError:
            pass # Keep defaults if path is too short

        return {
            "class_name": class_name,
            "subject_name": subject_name, 
            "chapter_name": chapter_name.replace('_', ' ').title(), # Clean chapter name
            "source_file": file_path
        }
    
    def analyze_existing_questions_batch(self, questions_data: List, file_context: Dict) -> List[str]:
        """Analyze existing questions in one batch call to identify subtopics"""
        if not questions_data:
            return ["General"]
        
        sample_questions_text = []
        for i, q_data in enumerate(questions_data[:10]): # Sample up to 10 questions
            question_text = ""
            if isinstance(q_data, dict):
                question_text = (q_data.get('question', '') or 
                               q_data.get('text', '') or 
                               str(q_data.get('prompt', ''))) # Added 'prompt' as a common key
            else:
                question_text = str(q_data)
            
            if question_text.strip():
                sample_questions_text.append(f"{i+1}. {question_text[:200]}") # Truncate long questions
        
        if not sample_questions_text:
            return ["General", "Key Concepts", "Problem Solving"] # Default if no text found

        analysis_prompt = f"""
        Analyze these sample questions from Class: {file_context['class_name']}, Subject: {file_context['subject_name']}, Chapter: {file_context['chapter_name']}.

        Sample Questions:
        {chr(10).join(sample_questions_text)}

        Based on these questions, identify 3 to 5 main distinct subtopics covered in this chapter.
        Respond ONLY with a valid JSON array of subtopic names. Example:
        ["Subtopic 1", "Subtopic 2", "Subtopic 3"]
        """
        
        try:
            response_text = self._send_request_with_retry(analysis_prompt, max_retries=2)
            # Try to extract JSON array specifically
            json_match = re.search(r'\[\s*("([^"]|\\")*"\s*,\s*)*"([^"]|\\")*"\s*\]', response_text, re.DOTALL)
            if not json_match: # Fallback for simpler regex if above fails
                 json_match = re.search(r'\[.*?\]', response_text, re.DOTALL)

            if json_match:
                subtopics_str = json_match.group(0)
                subtopics = json.loads(subtopics_str)
                if isinstance(subtopics, list) and all(isinstance(s, str) for s in subtopics) and subtopics:
                    return [s.strip() for s in subtopics if s.strip()]
                else:
                    print(f"⚠️ Subtopic analysis returned non-list or empty list: {subtopics_str}")
            else:
                print(f"⚠️ Could not extract JSON array for subtopics from response: {response_text[:200]}...")
        
        except json.JSONDecodeError as e:
            print(f"⚠️ Subtopic analysis JSON parsing failed: {e}. Response: {response_text[:200]}...")
        except Exception as e:
            print(f"⚠️ Subtopic analysis failed with general error: {e}")
        
        return ["General Overview", "Core Concepts", "Applications", "Problem Sets"] # Fallback subtopics

    def generate_questions_for_subtopic(self, subtopic: str, file_context: Dict, sample_questions: List[str],selectedDifficulties: List[str],selectedQuestionTypes: List[str],num_questions_to_generate) -> List[Dict]:
        """Generate N questions for a specific subtopic in one API call"""
        
        sample_text = "\n".join(sample_questions[:3]) if sample_questions else "No samples provided."
        
        #num_questions_to_generate = 15 # Reduced from 20 to lower JSON size/complexity

        # Dynamically calculate question type distribution
        selectedQuestionTypes = [t.strip().lower() for t in selectedQuestionTypes]

        print('====================================', selectedQuestionTypes)
        num_q = num_questions_to_generate
        num_questions_per_type = num_q // len(selectedQuestionTypes)
        num_mcq = num_questions_per_type if 'mcq' in selectedQuestionTypes else 0
        num_short = num_questions_per_type if 'short answer' in selectedQuestionTypes else 0
        num_long = num_questions_per_type if 'long answer' in selectedQuestionTypes else 0
        num_fill = num_questions_per_type if 'fill in the blanks' in selectedQuestionTypes else 0
        num_single_word = num_questions_per_type if 'single word' in selectedQuestionTypes else 0
        num_integer = num_questions_per_type if 'integer type' in selectedQuestionTypes else 0
        num_numerical = num_questions_per_type if 'numerical type' in selectedQuestionTypes else 0
        num_multiple_correct = num_questions_per_type if 'multiple correct' in selectedQuestionTypes else 0
        num_tf =0
        remaining= num_q%len(selectedQuestionTypes)
        if remaining:
            num_mcq+=remaining
        

        # After calculating the counts for each type:
        type_list = (
            ["MCQ"] * num_mcq +
            ["Short Answer"] * num_short +
            ["Long Answer"] * num_long +
            ["Fill in the blanks"] * num_fill +
            ["Single Word"] * num_single_word +
            ["Integer Type"] * num_integer +
            ["Numerical Type"] * num_numerical +
            ["Multiple Correct"] * num_multiple_correct
        )
        random.shuffle(type_list)
        type_mix_str = ", ".join(type_list)

        q_type_mix_prompt = f"Use this random order: {type_mix_str}. Assign each type to one question in this order."
        print(q_type_mix_prompt)

        # Dynamic difficulty mix
        num_questions_per_difficulty=num_q//len(selectedDifficulties)
        num_easy = num_questions_per_difficulty if 'easy' in selectedDifficulties else 0
        num_medium = num_questions_per_difficulty if 'medium' in selectedDifficulties else 0
        num_hard = num_questions_per_difficulty if 'hard' in selectedDifficulties else 0
        remaining_difficulty = num_q % len(selectedDifficulties)
        if remaining_difficulty:
            num_easy+=remaining_difficulty

        difficulty_mix_prompt = f"{num_easy} Easy, {num_medium} Medium, {num_hard} Hard"

        generation_prompt = f"""
        Generate exactly {num_questions_to_generate} NEW, diverse, and curriculum-appropriate educational questions for:
        - Class: {file_context['class_name']}
        - Subject: {file_context['subject_name']}
        - Chapter: {file_context['chapter_name']}
        - Specific Subtopic: {subtopic}

        Reference Sample Questions (from the same chapter, for style and context ONLY - DO NOT REPEAT OR COPY THE QUESTION TYPE FROM THESE):
        {sample_text}

        Strict Requirements:

        1. Total Questions: Exactly {num_questions_to_generate}.
        2. Question Types: {q_type_mix_prompt}. Ensure the sum of types equals {num_questions_to_generate}.
           The possible types are: "MCQ", "Short Answer", "Long Answer", "Fill in the blanks", "Single Word", "Integer Type", "Numerical Type", "Multiple Correct".
           For "Single Word", the answer should be a single word only. For "Integer Type", the answer must be an integer value only.
        3. Difficulty Levels: {difficulty_mix_prompt}. Ensure the sum of difficulties equals {num_questions_to_generate}.
        4. MCQs: Must have exactly 4 unique options, labeled "A", "B", "C", "D".
        5. Answer Key Words: Provide 3-5 relevant key terms for validating short/long answers. For MCQs, this can be empty or refer to the correct option's content.
        6. Uniqueness: All generated questions must be new and distinct from each other and the sample questions.
        7.IMPORTANT: If a question includes phrases like "Which of the following..." or "Select all that apply", it must be classified as "Multiple Correct" or "MCQ" and include exactly 4 options.

        RESPONSE FORMAT:
        Respond with ONLY a single, VALID JSON array of question objects.
        NO MARKDOWN (like ```json), NO INTRODUCTORY TEXT, NO EXPLANATIONS, NO TRAILING COMMAS.
        Each object in the array must follow this exact structure:
        {{
          "question": "The full question text.",

          "typeofquestion": "MCQ" or "Short Answer" or "Long Answer" or "Fill in the blanks" or "Single Word" or "Integer Type" or "Numerical Type" or "Multiple Correct",
          "options": ["Option A text", "Option B text", "Option C text", "Option D text"] (empty array [] if not MCQ or Multiple Correct),
          "difficulty": "Easy" or "Medium" or "Hard",
          "answer": "The complete, correct answer. For Fill in the blanks, provide the missing word(s). For MCQ, state the correct option letter AND text e.g., 'A. Option A text'.For Multiple Correct, list all correct option letters AND texts separated by semicolons, e.g., 'A. Option A text; C. Option C text'. For Single Word, answer must be a single word. For Integer Type, answer must be an integer.",
          "answer_key_words": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"] (can be less than 5)
        }}
        - MCQs must have exactly 4 options in a list under the key 'options'.
        - All fields are mandatory. If a field is missing or empty, the question will be discarded.


        Begin the response directly with '['. End the response directly with ']'.
        Generate questions for the subtopic: {subtopic}.
        """
        
        raw_response_text = ""
        json_str_to_parse = ""
        try:
            raw_response_text = self._send_request_with_retry(generation_prompt, max_retries=3)
            
            # Attempt to extract JSON array
            # 1. Look for ```json ... ``` blocks
            match_md_json = re.search(r'```json\s*([\s\S]*?)\s*```', raw_response_text, re.DOTALL)
            if match_md_json:
                json_str_to_parse = match_md_json.group(1).strip()
            else:
                # 2. Fallback: find the first '[' and last ']'
                first_bracket = raw_response_text.find('[')
                last_bracket = raw_response_text.rfind(']')
                if first_bracket != -1 and last_bracket != -1 and last_bracket > first_bracket:
                    json_str_to_parse = raw_response_text[first_bracket : last_bracket+1].strip()
                else: # If no clear array structure found by brackets.
                    json_str_to_parse = raw_response_text.strip() # Assume the whole thing might be JSON

            if not json_str_to_parse:
                raise ValueError("Extracted JSON string is empty.")

            questions_data = json.loads(json_str_to_parse)
            
            if not isinstance(questions_data, list):
                raise ValueError(f"Parsed JSON is not a list, but type: {type(questions_data)}")

            formatted_questions = []
            for idx, q_data in enumerate(questions_data[:num_questions_to_generate]): # Ensure max N questions
                if not isinstance(q_data, dict): # Skip malformed items
                    print(f"⚠️ Skipping malformed question data item for {subtopic}: {str(q_data)[:100]}")
                    continue

                # Assign type from randomized list
                q_type = type_list[idx] if idx < len(type_list) else "Short Answer"
                


                formatted_q = {
                    "Class": file_context['class_name'],
                    "subject": file_context['subject_name'],
                    "chapter": file_context['chapter_name'],
                    "Subtopic": subtopic,
                    "question": str(q_data.get('question', '')).strip(),
                    "typeofquestion": q_type,
                    "options": q_data.get('options', []) if isinstance(q_data.get('options'), list) else [],
                    "difficulty": str(q_data.get('difficulty', 'Medium')),
                    "answer": str(q_data.get('answer', '')).strip(),
                    "answer_key_words": q_data.get('answer_key_words', []) if isinstance(q_data.get('answer_key_words'), list) else []
                }
                if q_type == "MCQ":
                    options = q_data.get('options', [])
                    if not isinstance(options, list) or len(options) != 4:
                        print(f"⚠️ Skipping MCQ due to invalid/missing options: {q_data.get('question', '')[:100]}")
                        continue
                    formatted_q["options"] = options

                
                if formatted_q["question"]: # Only add if question text exists
                    formatted_questions.append(formatted_q)
            
            with self._lock:
                self.processed_count += len(formatted_questions)
            
            return formatted_questions
            
        except json.JSONDecodeError as e:
            print(f"❌ JSONDecodeError for {subtopic} ({file_context['chapter_name']}): {e}")
            print(f"   Problematic JSON string (approx first 500 chars): ```\n{json_str_to_parse[:500]}...\n```")
            with self._lock:
                self.failed_subtopic_generations += 1
        except ValueError as e: # Catching custom ValueErrors or other issues
            print(f"❌ ValueError during question generation/parsing for {subtopic} ({file_context['chapter_name']}): {e}")
            print(f"   Raw response (approx first 500 chars): ```\n{raw_response_text[:500]}...\n```")
            with self._lock:
                self.failed_subtopic_generations += 1
        except Exception as e: # Catch other exceptions like API errors propagated from _send_request_with_retry
            print(f"❌ Error generating questions for {subtopic} ({file_context['chapter_name']}): {type(e).__name__} - {e}")
            # The error from _send_request_with_retry already includes details
            with self._lock:
                self.failed_subtopic_generations += 1
        
        return []

    def process_json_file(self, file_path: str,selectedDifficulties:List[str],selectedQuestionTypes:List[str],num_questions_to_generate, chapter_progress: Optional[tqdm] = None) -> List[Dict]:
        """Process a single JSON file efficiently with detailed progress tracking"""
        file_path_obj = Path(file_path)
        chapter_name_for_desc = file_path_obj.stem[:30] # Truncate for display

        if chapter_progress:
            chapter_progress.set_description(f"Chapter: {chapter_name_for_desc}")
        
        file_context = self.extract_file_context(file_path)
        
        try:
            if chapter_progress: chapter_progress.set_postfix_str("Loading file...")
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            existing_questions_raw = []
            if isinstance(data, list):
                existing_questions_raw = data
            elif isinstance(data, dict):
                # Common keys for question lists
                for key in ['questions', 'prompts' 'items', 'data', 'content', 'qna_pairs']:
                    if key in data and isinstance(data[key], list):
                        existing_questions_raw = data[key]
                        break
                if not existing_questions_raw and data: # If it's a dict but no list found, treat dict as single item
                    existing_questions_raw = [data] 
            
            if chapter_progress: chapter_progress.set_postfix_str("Analyzing content...")
            sample_questions_for_gen = [] # For generate_questions_for_subtopic context
            for q_data in existing_questions_raw[:5]: # Sample up to 5 existing questions for context
                text = ""
                if isinstance(q_data, dict):
                    text = q_data.get('question', '') or q_data.get('text', '') or q_data.get('prompt', '') or str(q_data)
                else:
                    text = str(q_data)
                if text.strip():
                    sample_questions_for_gen.append(text[:150]) # Truncate for prompt

            subtopics = self.analyze_existing_questions_batch(existing_questions_raw, file_context)
            
            if chapter_progress: chapter_progress.set_postfix_str(f"Found {len(subtopics)} subtopics")
            
            all_generated_questions = []
            if not subtopics: # Ensure there's at least one subtopic to process
                subtopics = ["General " + file_context['chapter_name']]

            # Use a nested tqdm for subtopics if chapter_progress is available
            subtopic_pbar_context = tqdm(total=len(subtopics), 
                                         desc=f"  └─ Subtopics ({chapter_name_for_desc})", 
                                         leave=False, position=1, ascii=True,
                                         bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}]') \
                                  if chapter_progress else None # Context manager for tqdm

            try: # For the subtopic_pbar context manager
                actual_subtopic_pbar = subtopic_pbar_context.__enter__() if subtopic_pbar_context else None
                
                # Limit concurrent subtopic workers to self.max_workers or number of subtopics
                num_subtopic_workers = min(len(subtopics), self.max_workers)

                with ThreadPoolExecutor(max_workers=num_subtopic_workers) as executor:
                    future_to_subtopic = {
                        executor.submit(self.generate_questions_for_subtopic, subtopic, file_context, sample_questions_for_gen,selectedDifficulties,selectedQuestionTypes,num_questions_to_generate): subtopic
                        for subtopic in subtopics
                    }
                    
                    for future in as_completed(future_to_subtopic):
                        subtopic_name = future_to_subtopic[future]
                        try:
                            questions_for_subtopic = future.result(timeout=120) # Increased timeout for API call
                            all_generated_questions.extend(questions_for_subtopic)
                            
                            if actual_subtopic_pbar:
                                actual_subtopic_pbar.set_description(f"  └─ {subtopic_name[:20]}...")
                                actual_subtopic_pbar.set_postfix_str(f"{len(questions_for_subtopic)} Qs")
                        except Exception as e:
                            print(f"  └─ ⚠️ Error processing subtopic '{subtopic_name}': {str(e)[:100]}")
                            if actual_subtopic_pbar:
                                actual_subtopic_pbar.set_postfix_str(f"Failed: {str(e)[:30]}")
                        finally:
                             if actual_subtopic_pbar: actual_subtopic_pbar.update(1)
            finally:
                if subtopic_pbar_context: subtopic_pbar_context.__exit__(None, None, None)

            if chapter_progress:
                chapter_progress.set_postfix_str(f"Done: {len(all_generated_questions)} Qs")
            
            return all_generated_questions
            
        except FileNotFoundError:
            if chapter_progress: chapter_progress.set_postfix_str("File not found!")
            print(f"❌ File not found: {file_path}")
        except json.JSONDecodeError:
            if chapter_progress: chapter_progress.set_postfix_str("Invalid JSON in file!")
            print(f"❌ Invalid JSON in file: {file_path}")
        except Exception as e:
            if chapter_progress: chapter_progress.set_postfix_str(f"Error: {str(e)[:30]}")
            print(f"❌ Unexpected error processing file {file_path_obj.name}: {e}")
            # Consider if this should increment failed_count or if that's just for API calls
        
        return [] # Return empty list on error processing the file itself

    def process_directory(self, directory_path: str,selectedQuestionTypes,selectedDifficulties,num_questions_to_generate) -> Dict[str, List[Dict]]:
        """Process all JSON files in directory with detailed progress tracking"""
        json_files = list(Path(directory_path).rglob('*.json')) # Use rglob for recursive search
        
        if not json_files:
            print(f"❌ No JSON files found in directory: {directory_path}")
            return {}
        
        print(f"\n📚 Found {len(json_files)} JSON files (chapters) to process in '{directory_path}'")
        
        results_by_file: Dict[str, List[Dict]] = {}
        
        # Main progress bar for chapters
        # Limit concurrent file processing to 2, as each file can spawn self.max_workers for subtopics
        # This means total concurrent API calls can be up to 2 * self.max_workers
        # Adjust 'max_file_workers' if API rate limits are an issue or if you have many small files.
        max_file_workers = 2 
        
        with tqdm(total=len(json_files), 
                 desc="📖 Processing Chapters", 
                 position=0, ascii=True,
                 bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]') as chapter_pbar:
            
            with ThreadPoolExecutor(max_workers=min(len(json_files), max_file_workers)) as executor:
                future_to_file = {
                    # Pass the chapter_pbar instance to process_json_file if you want it to update description
                    # However, the current process_json_file creates its own sub-progress bar logic for subtopics
                    # and uses the passed pbar just for description setting.
                    # For simplicity with concurrent file processing, we'll let the main pbar handle file progress.
                    executor.submit(self.process_json_file, str(json_file_path),selectedDifficulties,selectedQuestionTypes,num_questions_to_generate): str(json_file_path)
                    for json_file_path in json_files
                }
                
                for future in as_completed(future_to_file):
                    source_file_path_str = future_to_file[future]
                    chapter_name = Path(source_file_path_str).stem
                    
                    try:
                        generated_questions = future.result() # Contains list of question dicts
                        results_by_file[source_file_path_str] = generated_questions
                        if generated_questions:
                            chapter_pbar.set_postfix_str(f"✅ {chapter_name[:25]}: {len(generated_questions)} Qs")
                        else:
                            chapter_pbar.set_postfix_str(f"ℹ️ {chapter_name[:25]}: No Qs generated")
                        
                    except Exception as e:
                        # This catches errors from process_json_file if they weren't handled internally
                        # or errors from the future itself.
                        chapter_pbar.set_postfix_str(f"❌ {chapter_name[:25]}: Failed")
                        print(f"\n  ❗ Critical error processing file {chapter_name}: {e}")
                    finally:
                        chapter_pbar.update(1)
                        # time.sleep(0.05) # Small delay for UI update, optional
        
        return results_by_file
    
    def process_input(self, input_path: str,selectedQuestionTypes,selectedDifficulties,num_questions_to_generate) -> Dict[str, List[Dict]]:
        """Process input - can be a file or directory with progress tracking"""
        path_obj = Path(input_path)
        if path_obj.is_file() and path_obj.suffix == '.json':
            print(f"\nProcessing single file: {path_obj.name}")
            with tqdm(total=1, desc=f" Chapter: {path_obj.stem[:30]}", ascii=True, position=0) as pbar:
                result = self.process_json_file(str(path_obj),selectedQuestionTypes,selectedDifficulties,num_questions_to_generate, pbar) # Pass pbar
                # pbar.update(1) # process_json_file's own flow will mark completion
                return {str(path_obj): result} if result else {} # Only include if questions were generated
                
        elif path_obj.is_dir():
            return self.process_directory(str(path_obj),selectedQuestionTypes,selectedDifficulties,num_questions_to_generate)
        else:
            print(f"❌ Invalid input path (not a .json file or directory): {input_path}")
            return {}


    def save_results(self, results_by_file: Dict[str, List[Dict]], input_path_str: str):    
        """Save results under Generated_Questions at the same level as input_path"""

        input_path = Path(input_path_str).resolve()
        is_file = input_path.is_file()

        # Base folder (e.g., "Class 10") and its parent (e.g., Downloads)
        base_input_folder = input_path.parent.parent if is_file else input_path.parent
        base_folder_name = base_input_folder.name
        parent_of_base = base_input_folder.parent

        # Output root: Downloads/Generated_Questions
        output_root = parent_of_base / "Generated_Questions" / base_folder_name
        print(f"✅ Output root: {output_root}")
        output_root.mkdir(parents=True, exist_ok=True)

        for source_file, questions in results_by_file.items():
            if not questions:
                continue

            source_file_path = Path(source_file).resolve()

            try:
                # Relative to the base input folder (e.g., '10_biology/chapter1.json')
                rel_path = source_file_path.relative_to(base_input_folder)
            except ValueError:
                rel_path = source_file_path.name

            output_file = output_root / rel_path
            output_file.parent.mkdir(parents=True, exist_ok=True)

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(questions, f, indent=2, ensure_ascii=False)

            print(f"💾 Saved {len(questions)} questions to {output_file}")



 
    def test_connection(self):
        """Test the API connection and model functionality"""
        print("\n🧪 Testing API connection and model...")
        try:
            test_prompt = "Generate a very short, simple test question about basic science. Respond with only the question text."
            # Use a temporary config for testing to ensure a quick response
            test_gen_config = genai.types.GenerationConfig(max_output_tokens=50, temperature=0.1)
            
            response = self.model.generate_content(
                test_prompt,
                generation_config=test_gen_config, # Use test config
                safety_settings=self.safety_settings
            )
            
            if response.text and not ("Error:" in response.text): # Basic check
                print("✅ API connection test successful!")
                print(f"   🧪 Test response (first 100 chars): {response.text[:100]}...")
                return True
            elif response.prompt_feedback and response.prompt_feedback.block_reason:
                 print(f"❌ API test failed: Content blocked. Reason: {response.prompt_feedback.block_reason.name}")
                 return False
            else:
                print(f"❌ API test failed: Received an unexpected or empty response: '{response.text[:100]}...'")
                return False
                
        except Exception as e:
            print(f"❌ API connection test critically failed: {e}")
            return False


def main():
    API_KEY = os.getenv("GOOGLE_API_KEY", "").strip() 
    print("🚀 Initializing Optimized Gemini Question Generator...")
    
    try:
        processor = OptimizedGeminiQuestionProcessor(API_KEY, max_workers=3) # Max 3 subtopics concurrently per file
        print("✓ Processor initialized successfully!")
        
        if not processor.test_connection():
            print("\n❌ API Connection test failed. Please check your API key, internet connection, and model availability.")
            print("   Ensure 'gemini-1.5-flash-latest' or a similar model is enabled for your project.")
            return
            
    except Exception as e:
        print(f"❌ Error initializing processor: {e}")
        return
    
    input_path = input("\n📂 Enter path to process (folder or single .json file): ").strip().strip("'\"") # Strip quotes
    
    if not Path(input_path).exists():
        print(f"❌ Path does not exist: {input_path}")
        return
    
    print(f"\n🚀 Starting optimized processing for: {input_path}")
    start_time = time.time()

    selectedQuestionTypes = ["MCQ", "Short Answer", "Long Answer", "fill in the blanks", "Single word", "Integer Type", "Numerical Type", "multiple correct"]
    selectedDifficulties = ["Easy", "Medium", "Hard"]
    num_questions_to_generate = 10

    results = processor.process_input(
        input_path,
        selectedQuestionTypes,
        selectedDifficulties,
        num_questions_to_generate
    )

    end_time = time.time()
    processing_duration = end_time - start_time
    print(f"\n⏱️  Total processing phase duration: {processing_duration:.2f} seconds")

    if results or processor.failed_subtopic_generations > 0 : # Save even if some parts failed, to see what worked
        print("\n💾 Saving results...")
        processor.save_results(results, input_path)
        
        # Final stats from processor instance
        # total_questions_generated = processor.processed_count
        # print(f"📈 Total questions successfully generated by API: {total_questions_generated}")
        # if processing_duration > 0 and total_questions_generated > 0:
        #     print(f"⚡ Approx. generation rate: {total_questions_generated / processing_duration:.1f} questions/second (API successes)")
    else:
        print("\n🤷 No questions were generated or processed successfully. Nothing to save.")

if __name__ == "__main__":
    main()