# AI Resume Intelligence System

An intelligent candidate-focused resume analysis, two-mode ATS scoring, resume coaching, and interview preparation system built with Python, Streamlit, SQLite, Scikit-learn, and Sentence-Transformers.

## Features

- **Resume Upload & Parsing**: PDF text extraction (`pdfplumber`), SHA-256 deduplication, contact info, skill, education, and experience extraction.
- **Two-Mode ATS Scoring**:
  - **With Job Description**: Weighted keyword ATS score, skill-gap breakdown, JD skill importance, TF-IDF semantic similarity, Hybrid Match Score, and experimental MiniLM contextual similarity.
  - **Auto-ATS (Without Job Description)**: Evaluates resume readiness and automatically matches your summary and skills against related benchmark job roles.
- **Actionable Resume Improvement Suggestions**: Structural audit (contact details, standard sections, quantified metrics, action verbs, word count), tailored summary draft, JD-prioritized edits, and optional Gemini AI rewrite coaching (with deterministic local fallback).
- **Interview Preparation Coach** (`pages/2_Interview_Prep.py`): Generates technical, skill-gap, resume deep-dive, and STAR behavioral questions with talking points, interactive practice-answer evaluation, and optional Gemini AI mock prep.

## Technology Stack

- Python, Streamlit, SQLite
- `pdfplumber`, Scikit-learn, Sentence-Transformers, PyTorch
- Optional: `google-genai` (`GEMINI_API_KEY`) for AI-assisted resume rewrites and interview coaching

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

### 3. *(Optional)* Configure Gemini AI Assistance

Without an API key, all features work offline using the local deterministic engine. To enable Gemini-powered resume rewrites and interview coaching:

1. Open [Google AI Studio](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Click **Create API key** and copy the generated key (`AQ...` or `AIza...`).
3. Copy `.env.example` to `.env` in the project root and paste your key:
   ```env
   GEMINI_API_KEY=your_copied_api_key_here
   ```
   *(Alternatively, paste the key directly in the app's sidebar and click **Test Gemini Key**.)*

### 4. Initialize the database and run the app

```bash
python -m database.schema
streamlit run app.py
```

## Running Tests

```bash
pytest -v
```

## Project Structure

```text
AI-Resume-Intelligence-System/
├── app.py                     # Main Streamlit app (Resume Upload, Readiness Audit, Two-Mode ATS)
├── .streamlit/
│   └── config.toml            # Streamlit light-slate & royal-blue theme
├── ui/
│   └── components.py          # Shared CSS, hero banner, skill chips, and priority cards
├── pages/
│   └── 2_Interview_Prep.py    # Interview Preparation Coach page
├── resume_parser/             # PDF extraction, hashing, contact, skill, education & experience parsers
├── preprocessing/             # Text normalization and cleanup
├── feature_engineering/       # Candidate profile builder
├── ats/                       # ATS scoring, Auto-ATS role matching, skill gaps, TF-IDF & resume improver
├── interview_prep/            # Interview question generation & answer rubric feedback
├── ml_models/                 # MiniLM semantic similarity & Gemini configuration/helper
├── database/                  # SQLite connection, schema & CRUD operations
├── experiments/               # Offline TF-IDF vs MiniLM evaluation scripts
├── tests/                     # Unit tests organized by module
├── pytest.ini
├── requirements.txt
└── .env.example
```
