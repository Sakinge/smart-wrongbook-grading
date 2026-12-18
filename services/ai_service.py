import json
import re
import base64
from openai import OpenAI
from config import Config
from models import UserSettings


def _get_api_key():
    """Get API key: Config.DEEPSEEK_API_KEY first, UserSettings as override only if Config is empty."""
    try:
        from flask import g
        if hasattr(g, '_cached_api_key'):
            return g._cached_api_key
    except Exception:
        pass

    # Config (.env) takes priority as the system default
    config_key = Config.DEEPSEEK_API_KEY
    if config_key and config_key != 'sk-your-api-key-here':
        return config_key

    # If config is not set, try user's personal settings
    try:
        from flask_login import current_user
        if current_user and current_user.is_authenticated:
            settings = UserSettings.query.filter_by(user_id=current_user.id).first()
            if settings and settings.api_key_encrypted:
                key = _decrypt_api_key(settings.api_key_encrypted)
                if key:
                    return key
    except Exception:
        pass

    return config_key  # Return even the placeholder so error messages are clear


def _encrypt_api_key(key):
    """Simple obfuscation for API key storage."""
    mask = "ZuoyepigaiSecretMask2024"
    result = []
    for i, c in enumerate(key):
        result.append(chr(ord(c) ^ ord(mask[i % len(mask)])))
    return ''.join(result)


def _decrypt_api_key(encrypted):
    """Decrypt the obfuscated API key."""
    return _encrypt_api_key(encrypted)  # XOR is symmetric


def _get_client():
    """Get an OpenAI client configured for DeepSeek."""
    api_key = _get_api_key()
    return OpenAI(api_key=api_key, base_url=Config.DEEPSEEK_BASE_URL)


def _call_chat(system, user, temp=0.3, max_tokens=2000):
    """Call DeepSeek chat completion."""
    client = _get_client()
    response = client.chat.completions.create(
        model=Config.DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temp,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


# Note: DeepSeek chat model does NOT support vision/image_url content blocks.
# For images, we use local OCR (easyocr) to extract text first, then send text to chat API.
# This is handled in file_service.extract_text_from_image().
# The unified flow is: file → extract_text → chat API → structured questions


def _extract_json(text):
    """Extract JSON from text that may be wrapped in markdown code fences."""
    if not text:
        return {}
    # Try to find JSON in markdown code block
    match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    # Try to find raw JSON object
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        text = match.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


# ============================================================
# Prompts
# ============================================================

EXTRACT_PROMPT = """You are a homework OCR and parsing assistant. Analyze the provided image of homework or test paper.
Extract ALL questions visible in the image. For each question, identify:
- question_number: the question number (integer)
- title: the full question text/content
- student_answer: the student's written answer (if visible)
- reference_answer: leave empty unless a reference/correct answer is visible

Return a JSON object in this exact format:
```json
{
  "questions": [
    {
      "question_number": 1,
      "title": "question text here",
      "student_answer": "student answer here",
      "reference_answer": ""
    }
  ]
}
```

Important rules:
- Extract ALL visible questions, not just a subset
- If no student answer is visible, set student_answer to empty string ""
- If the question has multiple parts (a, b, c), treat each as a separate question
- Do NOT make up answers - only extract what is actually visible on the page
- Return ONLY the JSON, no additional text outside the code block"""

GRADING_PROMPT = """You are an expert teacher grading student homework. Grade the following answer carefully and fairly.

Subject: {subject}
Question: {title}
Correct/Reference Answer: {correct_answer}
Student's Answer: {student_answer}

Evaluate the student's answer against the correct answer. Consider:
1. Is the final answer correct?
2. Is the reasoning/approach sound (if applicable)?
3. Are there any calculation errors?
4. Partial credit may be given for partially correct answers.

Return your evaluation as a JSON object:
```json
{{
  "score": 85,
  "is_correct": true,
  "feedback": "Detailed feedback explaining the grade...",
  "error_reason": "If incorrect, explain why the answer is wrong. If correct, leave empty string.",
  "knowledge_point": "The main knowledge point this question tests"
}}
```

Score: 0-100 scale. is_correct: true if score >= 60, false otherwise.
Return ONLY the JSON, no additional text."""

WRONG_PROMPT = """You are an AI learning analyst. Analyze a student's wrong answer to understand the underlying problem.

Subject: {subject}
Question: {title}
Correct Answer: {correct_answer}
Student's Answer: {student_answer}
Error Description: {error_desc}

Analyze why the student got this question wrong and provide actionable insights.

Return your analysis as a JSON object:
```json
{{
  "ai_tags": "tag1,tag2,tag3",
  "error_reason": "Detailed analysis of why the student made this mistake",
  "review_suggestion": "Specific advice on how to study and improve on this topic"
}}
```

ai_tags: 3-5 comma-separated knowledge point tags related to this question
error_reason: In-depth analysis of the specific error pattern
review_suggestion: Concrete, actionable review advice
Return ONLY the JSON, no additional text."""

ANALYSIS_PROMPT = """You are an AI learning advisor. Based on the student's performance statistics, provide personalized learning advice.

Performance Data:
{stats_json}

Analyze the student's performance and provide:
1. Overall assessment of their learning progress
2. Specific weak areas that need attention
3. Actionable study recommendations

Return your analysis as a JSON object:
```json
{{
  "suggestion_text": "A comprehensive, encouraging analysis in English. 2-3 paragraphs. Be specific about what to improve.",
  "weak_points": ["weak point 1", "weak point 2", "weak point 3"]
}}
```

The suggestion should be in English and should be encouraging while being honest about areas for improvement.
Return ONLY the JSON, no additional text."""


# ============================================================
# Public API Functions
# ============================================================

def extract_questions_from_text(text_content):
    """Extract questions from text content using chat API."""
    system = """You are a homework parsing assistant. Extract all questions from the provided text.
For each question, identify:
- question_number: the question number (integer)
- title: the full question text
- student_answer: any student answer present in the text
- reference_answer: leave empty unless a reference answer is explicitly marked

Return as JSON: {"questions": [{"question_number": 1, "title": "...", "student_answer": "...", "reference_answer": ""}]}
Return ONLY the JSON, no additional text."""
    text = _call_chat(system, f"Extract all questions from the following text:\n\n{text_content[:8000]}")
    result = _extract_json(text)
    questions = result.get('questions', [])
    for q in questions:
        q.setdefault('title', '')
        q.setdefault('student_answer', '')
        q.setdefault('reference_answer', '')
        q.setdefault('question_number', 0)
    return questions


def grade_answer(subject, title, correct_answer, student_answer):
    """Grade a single answer using AI."""
    user_prompt = GRADING_PROMPT.format(
        subject=subject or 'General',
        title=title or 'Unknown question',
        correct_answer=correct_answer or 'No reference answer',
        student_answer=student_answer or 'No answer provided'
    )
    system = "You are an expert teacher. Grade the student's answer fairly and return ONLY valid JSON."
    text = _call_chat(system, user_prompt)
    result = _extract_json(text)
    return {
        'score': result.get('score', 0),
        'is_correct': result.get('is_correct', False),
        'feedback': result.get('feedback', ''),
        'error_reason': result.get('error_reason', ''),
        'knowledge_point': result.get('knowledge_point', ''),
    }


def analyze_wrong(subject, title, student_answer, correct_answer, error_desc):
    """Analyze a wrong answer for deeper insights."""
    user_prompt = WRONG_PROMPT.format(
        subject=subject or 'General',
        title=title or 'Unknown question',
        correct_answer=correct_answer or 'No reference answer',
        student_answer=student_answer or 'No answer provided',
        error_desc=error_desc or 'Incorrect answer'
    )
    system = "You are an AI learning analyst. Analyze the student's mistake and return ONLY valid JSON."
    text = _call_chat(system, user_prompt)
    return _extract_json(text)


def generate_suggestion(stats_json):
    """Generate personalized learning suggestions based on student stats."""
    user_prompt = ANALYSIS_PROMPT.format(stats_json=json.dumps(stats_json, ensure_ascii=False, indent=2))
    system = "You are an AI learning advisor. Generate personalized study advice in English and return ONLY valid JSON."
    text = _call_chat(system, user_prompt)
    return _extract_json(text)
