# converts JSON text into python objects and help you code read the AI's
import json
# provide regular expression, which can help niormalize answer by removing punctuation and other difference
import re
import requests
from difflib import SequenceMatcher
import os 




# This cominicates with the Ollame
OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/chat"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:4b"
)

# The following two functions are to detect question sthat are almost identical

def normalize_questions(text):
    """
    Normalize questions for duplicate comparison.
    """
    text = text.casefold()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()

    return text


def is_duplicate_questions(
    new_question,
    previous_questions,
    threshold=0.75
):
    """
    Check whether a question is too similar
    to previously generated questions.
    """

    new_normalized = normalize_questions(new_question)

    for previous_question in previous_questions:

        previous_normalized = normalize_questions(
            previous_question
        )

        similarity = SequenceMatcher(
            None,
            new_normalized,
            previous_normalized
        ).ratio()

        if similarity >= threshold:

            print("Duplicate question detected:")
            print(new_question)
            print(f"Similarity: {similarity:.2f}")

            return True

    return False

def is_duplicate_questions(new_questions, previous_questions, threshold=0.75):
    """
        Check whether a new question is too similar
        to previously generated questions
    """
    new_normalized = normalize_questions(new_questions)
    
    for previous_question in previous_questions:
        previous_nomalized = normalize_questions(previous_question)
        
        similarity = SequenceMatcher(
            None,
            new_normalized,
            previous_nomalized
        ).ratio()
        
        if similarity >= threshold:
            print(
                f"Duplicate question detected: "
                f"{new_questions}"
            )
            print(f"Similarity: {similarity:.2f}")
            
            return True
    return False


def normalize_answer(text):
    """
    Normalize answers for comparison.
    Ignores capitalization, whitespace, and surrounding punctuation.
    """

    if not isinstance(text, str):
        return ""

    text = text.casefold().strip()

    # Remove common introductory phrases.
   
    text = re.sub(
        r"^(?:yes,\s*)?(?:it['’]s|it is|the answer is|the correct answer is)\s*[:,-]?\s*",
        "",
        text
    )

    # Normalize whitespace.
    text = re.sub(r"\s+", " ", text)

    # Remove punctuation at the beginning and end.
    text = text.strip(" .,!?:;-")

    return text




def get_questions_count(source_text):
    '''
        Determine the number if quiz questions based on note lenght
    '''
    word_count = len(source_text.split())
    
    if word_count <= 500:
        return 3 
    elif word_count <= 1000:
        return 5
    elif word_count <= 2500:
        return 10
    elif word_count <= 5000:
        return 15
    else:
        return 20
    


def generate_quiz_questions_once(source_text, num_questions, previous_questions=None):
    """
    Generate multiple-choice questions from study notes using Ollama.
    """

    # Validate the input notes.
    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("The study notes do not contain any text.")

    # Validate the requested number of questions.
    if not isinstance(num_questions, int) or not 1 <= num_questions <= 20:
        raise ValueError("The number of questions must be between 1 and 20.")
    
    '''
        Prompt that tell the AI what to due.
        Returns JSON only. The prompt provides an  structure that AI shoul return.
    '''
    if previous_questions is None:
        previous_questions = []
    
    
    prompt = f"""
    /no_think

    You are a JSON-based multiple-choice quiz generation system.

    YOUR TASK:
    Create exactly {num_questions} multiple-choice questions
    based exclusively on the study notes provided.

    IMPORTANT INSTRUCTIONS:
    1. Generate exactly {num_questions} question objects.
    2. Every question must have exactly four unique choices.
    3. Exactly one choice must be correct.
    4. The correct_answer must exactly match one of the four choices.
    5. Every question must include a meaningful explanation.
    6. Each explanation must contain at least one complete sentence.
    7. Use only information found in the study notes.
    8. Do not summarize or rewrite the study notes.
    9. Do not return titles, sections, or additional information.
    10. Do not use option letters such as A, B, C, or D as answers.

    QUESTION VARIETY:
    1. Generate original questions using different concepts.
    2. Vary the wording and structure of each question.
    3. Avoid repeatedly testing the same concept.
    4. Include definitions, applications, comparisons, and examples.
    5. Do not simply reword another question.

    PREVIOUS QUESTIONS TO AVOID:

    {chr(10).join(f"- {question}" for question in previous_questions)}

    STRICT VARIETY REQUIREMENTS:
    1. Do not repeat any previous question.
    2. Do not paraphrase previous questions.
    3. Do not test the same underlying concept using different wording.
    4. Select different topics, facts, methods, and relationships.
    5. Explore information that has not been tested in previous quizzes.

    ANSWER REQUIREMENTS:
    1. First, create all four answer choices.
    2. Then select the correct answer from those choices.
    3. Copy the correct answer EXACTLY as written.
    4. Never put an explanation inside correct_answer.
    5. Never write phrases such as "Yes, this is correct."
    6. Never use an answer that does not exist in the choices.
    
    CHOICE REQUIREMENTS:
    1. Every question must have exactly four separate string choices.
    2. Each choice must be a complete, valid answer.
    3. Do not combine multiple choices into one string.
    4. Do not use empty strings.
    5. Do not repeat choices.
    6. JavaScript operators such as ==, ===, !=, and !==
    are different choices and must remain separate.

    REQUIRED JSON OUTPUT:

    Return ONLY a valid JSON object using this structure:

    {{
        "questions": [
            {{
                "question_text": "What does trim() do?",
                "choices": [
                    "Converts text to uppercase",
                    "Removes whitespace from both ends",
                    "Repeats a string",
                    "Reverses a string"
                ],
                "correct_answer": "Removes whitespace from both ends",
                "explanation": "The trim() method removes whitespace from the beginning and end of a string."
            }}
        ]
    }}

    FINAL VALIDATION:
    - The questions array must contain exactly {num_questions} objects.
    - Every object must contain question_text, choices, correct_answer, and explanation.
    - Each choices array must contain exactly four unique strings.
    - correct_answer must match one choice exactly.
    - Do not include fields outside the required JSON structure.
    - Do not include Markdown or commentary.
    - Return JSON only.

    STUDY NOTES BEGIN:
    {source_text}
    STUDY NOTES END:
    """
      
    
    """
        This schema is different from the prompt. The prompt tells the AI what to due
        the schema tells Ollama what structure the generated JSON must follow
    """
    
    quiz_schema = {
        "type": "object",
        "properties": {
            "questions": {
                "type": "array",
                "minItems": num_questions,
                "maxItems": num_questions,
                "items": {
                    "type": "object",
                    "properties": {
                        "question_text": {
                            "type": "string"
                        },
                        "choices": {
                            "type": "array",
                            "items": {
                                "type": "string"
                            },
                            "minItems": 4,
                            "maxItems": 4
                        },
                        "correct_answer": {
                            "type": "string",
                        },
                        "explanation": {
                            "type": "string"
                        }
                    },
                    "required": [
                        "question_text",
                        "choices",
                        "correct_answer",
                        "explanation"
                    ],
                    "additionalProperties": False
                }
            }
        },
        "required": ["questions"],
        "additionalProperties": False
    }
            
         
    # Send the request to Ollama.
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                "think": False, # Request that the model's seperate thinking mode be disabled
                "format": quiz_schema, #request a JSON-formatted reponse
                "stream": False, #Waites for the response instead of reciving incremental chunks
                "keep_alive": "30m",
                "options": {
                    "temperature": 0.7, #Increase more consistent output with less randomness
                    "repeat_penalty": 1.15, # Discourage repititive genration
                    "num_predict": min(8192, max(1024, num_questions * 300)), # Sets a maxumin of 8192 generated tokens
                },
            },
            timeout=300,
        )
        
        print("Ollama HTTP status:", response.status_code)
        print("Ollama raw response:")
        print(response.text[:5000])
        
    # Handles connection errors
    except requests.RequestException as exc:
        raise RuntimeError(
            "Could not connect to Ollama. "
            "Make sure Ollama is running."
        ) from exc

    # Handle HTTP errors.
    if not response.ok:
        raise RuntimeError(
            f"Ollama returned HTTP {response.status_code}: "
            f"{response.text[:2000]}"
        )

    # Parse Ollama's response.
    try:
        response_data = response.json()
        # Display Ollama performance metrics.
        total_time = response_data.get("total_duration", 0) / 1_000_000_000
        load_time = response_data.get("load_duration", 0) / 1_000_000_000
        prompt_time = response_data.get("prompt_eval_duration", 0) / 1_000_000_000
        generation_time = response_data.get("eval_duration", 0) / 1_000_000_000

        print(f"Total Ollama time: {total_time:.2f} seconds")
        print(f"Model loading time: {load_time:.2f} seconds")
        print(f"Prompt processing time: {prompt_time:.2f} seconds")
        print(f"Question generation time: {generation_time:.2f} seconds")
        print(f"Prompt tokens: {response_data.get('prompt_eval_count', 0)}")
        print(f"Generated tokens: {response_data.get('eval_count', 0)}")
    except ValueError as exc:
        raise RuntimeError(
            "Ollama returned a response that was not valid JSON."
        ) from exc

    message = response_data.get("message") or {}
    
    # Checking whether Ollama returned a seperated thinking reponse 
    thinking = message.get("thinking", "")
    
    if thinking:
        print("Ollama thinking reponse detected.")
        
    #Extract the actual generated content.
    content = message.get("content") or ""
    
    print("AI generated content:")
    print(content[:3000])

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError(
            "Ollama returned empty content. "
            f"Response details: {response_data}"
        )

    # Parse the generated quiz JSON.
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "The AI returned invalid quiz JSON. "
            f"Parsing error: {exc}. "
            f"Response preview: {content[:1000]}"
        ) from exc
        
    #checks the overall reponse structure
    if not isinstance(data, dict):
        raise RuntimeError("The AI response must be a JSON object.")

    questions = data.get("questions")

    # Verify the requested number of questions.
    if not isinstance(questions, list) or len(questions) != num_questions:
        actual_count = len(questions) if isinstance(questions, list) else 0
        raise RuntimeError(
            f"Expected {num_questions} questions, "
            f"but the AI returned {actual_count}."
        )

        
    # Keep track of questions generated in this quiz.
    questions_generated = []

    # Validate every question.
    for index, question in enumerate(questions, start=1):

        if not isinstance(question, dict):
            raise RuntimeError(
                f"Question {index} has an invalid format."
            )

        # Repair a malformed AI response where the question text
        # was accidentally used as a dictionary key.
        if "question_text" not in question:

            possible_question_keys = [
                key
                for key in question.keys()
                if isinstance(key, str)
                and key.strip().endswith("?")
            ]

            if len(possible_question_keys) == 1:
                malformed_key = possible_question_keys[0]
                question["question_text"] = malformed_key.strip()
                question.pop(malformed_key)

        question_text = question.get("question_text")
        choices = question.get("choices")
        correct_answer = question.get("correct_answer")
        explanation = question.get("explanation")

        # Validate question text.
        if not isinstance(question_text, str) or not question_text.strip():
            raise RuntimeError(
                f"Question {index} is missing its question text. "
                f"AI returned: {question!r}"
            )

        # Check for duplicates from previous quizzes
        # and questions already generated in this quiz.
        all_previous_questions = (
            previous_questions + questions_generated
        )

        if is_duplicate_questions(
            question_text,
            all_previous_questions
        ):
            raise RuntimeError(
                f"Question {index} is too similar to an existing question: "
                f"{question_text}"
            )

        # Save this question so the next question can be compared against it.
        questions_generated.append(question_text)

        # Validate choices.
        if (
            not isinstance(choices, list)
            or len(choices) != 4
            or not all(
                isinstance(choice, str) and choice.strip()
                for choice in choices
            )
        ):
            raise RuntimeError(
                f"Question {index} must have exactly four "
                "nonempty answer choices."
            )

        # Normalize choices and reject duplicates.
        normalized_choices = [
            normalize_answer(choice) for choice in choices
        ]

        if (
            any(not choice for choice in normalized_choices)
            or len(set(normalized_choices)) != 4
        ):
            raise RuntimeError(
                f"Question {index} has duplicate or invalid "
                "answer choices."
            )

        # Validate the correct answer.
        if not isinstance(correct_answer, str) or not correct_answer.strip():
            raise RuntimeError(
                f"Question {index} is missing its correct answer."
            )

        correct_answer = correct_answer.strip()

        # First, check whether the answer exactly matches a choice.
        matching_choices = [
            choice
            for choice in choices
            if normalize_answer(choice) == normalize_answer(correct_answer)
        ]

        if len(matching_choices) == 1:
            question["correct_answer"] = matching_choices[0]

        else:
            # Support answers such as A, B: Answer text, or C. Answer text.
            letter_match = re.match(
                r"^\s*([A-D])(?:\s*[:.)-]\s*|\s+|$)(.*)$",
                correct_answer,
                re.IGNORECASE
            )

            if letter_match:
                answer_letter = letter_match.group(1).upper()
                answer_text = letter_match.group(2).strip()

                answer_index = ["A", "B", "C", "D"].index(answer_letter)
                selected_choice = choices[answer_index]

                if (
                    answer_text
                    and normalize_answer(answer_text)
                    != normalize_answer(selected_choice)
                ):
                    raise RuntimeError(
                        f"Question {index} has an answer letter "
                        "that does not match its answer text."
                    )

                question["correct_answer"] = selected_choice

            else:
                raise RuntimeError(
                    f"Question {index} has a correct answer that "
                    f"does not match any choice. "
                    f"Answer: {correct_answer!r}; choices: {choices!r}"
                )

        # Validate the explanation.
        if not isinstance(explanation, str) or not explanation.strip():
            raise RuntimeError(
                f"Question {index} is missing its explanation."
            )

        return questions

def generate_quiz_questions(source_text, num_questions=5, previous_questions=None):
    """
    Generate a quiz and retry if the AI produces invalid questions.
    """

    if previous_questions is None:
        previous_questions = []

    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("The study notes do not contain any text.")

    if not isinstance(num_questions, int) or not 1 <= num_questions <= 20:
        raise ValueError("The number of questions must be between 1 and 20.")  
    
    word_count = len(source_text.split())
    
    print(f"Study notes contain {word_count} words.")
    print(f"Generating {num_questions} questions. ")
    
    max_attempts = 3
    last_error = None
    
    for attempts in range(1, max_attempts + 1 ):
        try:
            print(f"Quiz generation attempt {attempts}/{max_attempts}")
            
            return generate_quiz_questions_once(
                source_text, 
                num_questions,
                previous_questions
            )
            
        except RuntimeError as exc:
            
            last_error = exc
            print(f"Quiz genaration attempts {attempts} failed: {exc}")      
    
    raise RuntimeError(
        f"Quiz generation failed after {max_attempts} attempts."
        f"Last error: {last_error}"
    )  