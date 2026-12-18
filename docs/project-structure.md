# Project File Structure

```text
smart-wrongbook-grading/
├── app.py                     # Flask application factory, page routes, DB init
├── config.py                  # Configuration (env vars, DB URI, upload limits, DeepSeek API)
├── models.py                  # SQLAlchemy models (User, UserSettings, UploadSession, Question, AnswerRecord, WrongQuestion)
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variable template
├── .gitignore                 # Git ignore rules
├── LICENSE                    # MIT License
├── README.md                  # Project overview and quick start
├── routes/
│   ├── __init__.py
│   ├── auth.py                # Authentication APIs (/api/auth/register, login, logout, me)
│   ├── upload.py              # File upload & question extraction APIs (/api/upload/*)
│   ├── grading.py             # One-shot grading & session APIs (/api/grading/*)
│   ├── wrongbook.py           # Wrongbook CRUD, mastery, manual/doc import (/api/wrongbook/*)
│   ├── analysis.py            # Learning analytics & AI suggestions (/api/analysis/*)
│   └── settings.py            # User settings, API key, export, clear (/api/settings/*)
├── services/
│   ├── __init__.py
│   ├── ai_service.py          # DeepSeek API client, prompts, grading & analysis helpers
│   ├── analysis_service.py    # SQLAlchemy aggregation queries for dashboard & charts
│   └── file_service.py        # PDF/Word text extraction & file handling
├── static/
│   ├── css/
│   │   └── style.css          # Global styles (Bouncy Fluent Style)
│   └── js/
│       ├── api.js             # Frontend API wrapper, toast & confirm dialogs
│       ├── charts.js          # Chart.js rendering helpers
│       └── upload.js          # Drag-and-drop file uploader
├── templates/
│   ├── base.html              # Base layout with sidebar navigation
│   ├── login.html             # Login & registration page
│   ├── dashboard.html         # Main dashboard
│   ├── grading.html           # Grading center & wrongbook entry
│   ├── wrongbook.html         # Wrongbook list, filters & detail drawer
│   ├── analysis.html          # Learning analytics & AI diagnosis
│   └── settings.html          # Settings & data management
├── tests/
│   └── final_check.py         # End-to-end integration test script
└── docs/
    ├── presentation-outline.md
    ├── project-structure.md
    └── specs/
        ├── 2026-07-04-zuoyepigai-design.md
        └── 2026-07-04-zuoyepigai-v2-design.md
```
