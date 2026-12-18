# AI Smart Homework Grading & Wrongbook Platform

> AI-powered homework grading, automatic wrongbook collection, and personalized learning analytics built with Flask + SQLite + DeepSeek API.

## Features

- **One-Click Homework Grading**: Upload PDF or Word (`.docx`) homework files; AI extracts questions, grades answers, provides explanations, and tags knowledge points.
- **Smart Wrongbook**: Automatically collects wrong questions, supports manual entry and document import, provides deep AI error analysis & review suggestions, and tracks mastery status.
- **Learning Analytics**: Visualizes subject accuracy comparisons, top weak knowledge points, and 30-day learning trends via Chart.js, paired with AI-generated study advice.
- **User System & Settings**: Multi-user registration/login (`Flask-Login`), encrypted personal API key storage, data export (JSON), and one-click data reset.

## Tech Stack

- **Backend**: Python 3.10+, Flask, Flask-SQLAlchemy, Flask-Login, SQLite
- **AI**: DeepSeek Chat API (via OpenAI SDK)
- **Document Parsing**: `PyMuPDF` (`fitz`) / `pdfplumber` for PDF, `python-docx` for Word
- **Frontend**: Vanilla HTML/CSS/JS, Chart.js 4.4

## Quick Start

1. **Clone & Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set your `DEEPSEEK_API_KEY` (get one at https://platform.deepseek.com/).

3. **Run the Application**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

## Project Structure

See [docs/project-structure.md](docs/project-structure.md) for a detailed breakdown of all files and modules.

## Documentation

- [Project Structure](docs/project-structure.md)
- [Presentation Outline](docs/presentation-outline.md)
- [Design Spec v1](docs/specs/2026-07-04-zuoyepigai-design.md)
- [Design Spec v2](docs/specs/2026-07-04-zuoyepigai-v2-design.md)

## License

MIT License — see [LICENSE](LICENSE).
