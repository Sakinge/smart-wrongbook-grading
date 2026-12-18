# AI Smart Homework Grading Platform — Design Spec (v1)

## 1. Overview
A lightweight web application for students to upload homework documents (PDF/Word), receive automated AI grading, manage wrong questions, and view learning analytics.

## 2. Core Modules
- **Authentication**: Session-based login/registration with `Flask-Login` and `werkzeug.security` password hashing.
- **Document Processing**: Extract text from `.pdf` and `.docx` files using `PyMuPDF` / `pdfplumber` and `python-docx`.
- **AI Grading**: Send extracted homework text to DeepSeek Chat API with structured JSON output prompts.
- **Wrongbook**: Store incorrect answers in `wrong_questions` with `error_reason`, `ai_tags`, `review_suggestion`, and `mastery_status` (`Not Mastered` / `Mastered`).
- **Analytics**: Aggregate `AnswerRecord` and `WrongQuestion` data for dashboard overview, subject accuracy, and knowledge point distribution.
