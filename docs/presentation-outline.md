# Presentation Outline: AI Smart Homework Grading & Wrongbook Platform

## 1. Project Background & Motivation
- **Pain Points**: Manual homework grading is time-consuming; students struggle to organize wrong questions and identify weak knowledge points systematically.
- **Solution**: An end-to-end web platform that combines document parsing, LLM-based grading, automated wrongbook management, and data-driven learning diagnostics.

## 2. System Architecture
- **Frontend**: Responsive web UI built with HTML5, CSS3, Vanilla JS, and Chart.js.
- **Backend**: Flask + Blueprints (`auth`, `upload`, `grading`, `wrongbook`, `analysis`, `settings`).
- **Database**: SQLite with SQLAlchemy ORM (`User`, `UserSettings`, `UploadSession`, `Question`, `AnswerRecord`, `WrongQuestion`).
- **AI Engine**: DeepSeek Chat API via OpenAI-compatible SDK.

## 3. Core Features
1. **One-Click Homework Grading**: Upload PDF/Word homework -> extract text -> AI grades each question -> generate score, explanation, and knowledge point tags.
2. **Smart Wrongbook**: Auto-collects incorrect answers; supports manual entry and batch document import; provides AI error analysis, review suggestions, and mastery tracking.
3. **Learning Analytics**: Subject accuracy bar chart, Top-10 weak knowledge points chart, 30-day trend, and personalized AI study recommendations.
4. **Security & Data Control**: Per-user data isolation, encrypted API key storage, JSON data export, and one-click data reset.

## 4. Demo & Verification
- Live walkthrough of login -> one-click grading -> wrongbook detail drawer -> learning analytics -> settings.
- Automated end-to-end verification via `tests/final_check.py`.
