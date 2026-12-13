# AI Resume Intelligence System

An intelligent resume analysis, two-mode ATS scoring, resume coaching, interview preparation, and recruitment portal built with Python, Streamlit, SQLite, Scikit-learn, and Sentence-Transformers.

## Features

- **Resume Upload & Parsing**: PDF text extraction (`pdfplumber`), SHA-256 deduplication, contact info, skill, education, and experience extraction.
- **Two-Mode ATS Scoring**:
  - **With Job Description**: Weighted keyword ATS score, skill-gap breakdown, JD skill importance, TF-IDF semantic similarity, Hybrid Match Score, and experimental MiniLM contextual similarity.
  - **Auto-ATS (Without Job Description)**: Evaluates resume readiness and automatically matches your summary and skills against benchmark roles and active recruiter job openings.
- **Actionable Resume Improvement Suggestions**: Structural audit (contact details, standard sections, quantified metrics, action verbs, word count), tailored summary draft, JD-prioritized edits, and optional Gemini AI rewrite coaching (with deterministic local fallback).
- **Interview Preparation Coach** (`pages/3_Interview_Prep.py`): Generates technical, skill-gap, resume deep-dive, and STAR behavioral questions with talking points, interactive practice-answer evaluation, and optional Gemini AI mock prep.
- **Recruiter Portal** (`pages/2_Recruiter_Portal.py`): Job opening management (`Active`/`Inactive`), candidate profile browsing, and application status tracking.

## Technology Stack

- Python, Streamlit, SQLite
- `pdfplumber`, Scikit-learn, Sentence-Transformers, PyTorch
- Optional: `google-generativeai` (`GEMINI_API_KEY`) for AI-assisted resume rewrites and interview coaching

## Setup & Run

### 1. Clone and enter the repository

```bash
git clone <repository-url>
cd AI-Resume-Intelligence-System
```

### 2. Install dependencies

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Initialize the database and run the app

```bash
python -m database.schema
streamlit run app.py
```

*(Optional)* Set `GEMINI_API_KEY` in your environment or enter it in the sidebar to enable Gemini-powered rewrite and interview coaching suggestions. Without a key, all features run locally using the deterministic NLP engine.

## Running Tests

```bash
pytest -v
```
