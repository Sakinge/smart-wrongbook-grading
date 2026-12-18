# AI Smart Homework Grading Platform — Design Spec (v2)

## 1. Enhancements in v2
- **One-Shot Grading (`/api/grading/one-shot`)**: Streamlined single-request pipeline from file upload to full grading report and automatic wrongbook insertion.
- **Wrongbook Manual & Document Import**:
  - `POST /api/wrongbook/add`: Manual entry with duplicate detection and AI error analysis.
  - `POST /api/wrongbook/upload`: Batch import from PDF/Word documents.
- **Enhanced Analytics (`/analysis`)**:
  - Subject accuracy comparison chart.
  - Top 10 weak knowledge points chart.
  - AI-generated personalized study suggestions.
- **Settings & Data Management**:
  - Encrypted per-user API key storage (`UserSettings`).
  - Full JSON data export (`/api/settings/export`) and account data reset (`/api/settings/clear`).
