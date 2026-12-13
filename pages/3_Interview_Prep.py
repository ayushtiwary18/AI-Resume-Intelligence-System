import os
import streamlit as st

from ats.auto_matcher import evaluate_resume_without_jd
from database.operations import get_all_resumes, get_extracted_data_by_resume_id
from database.recruiter_operations import get_all_jobs
from database.schema import create_tables
from feature_engineering.profile_builder import build_candidate_profile
from interview_prep.question_generator import (
    evaluate_practice_answer,
    generate_ai_interview_prep,
    generate_interview_prep,
)
from preprocessing.cleaner import clean_text
from resume_parser.education_extractor import extract_education
from resume_parser.experience_extractor import extract_experience
from resume_parser.extractor import extract_text
from resume_parser.info_extractor import extract_email, extract_name, extract_phone
from resume_parser.skill_extractor import extract_skills


st.set_page_config(
    page_title="Interview Preparation",
    layout="wide",
)

create_tables()

st.title("Interview Preparation Coach")
st.caption(
    "Prepare targeted technical, project deep-dive, skill-gap, and behavioral "
    "interview questions based on your resume and optional job description."
)

with st.sidebar:
    st.subheader("AI Interview Coach")
    use_ai_prep = st.checkbox(
        "Enable AI Interview Coach (Gemini)",
        value=False,
        help="Uses Gemini when a key is configured; otherwise uses deterministic local questions.",
    )
    gemini_api_key = st.text_input(
        "Gemini API Key (optional)",
        value=os.getenv("GEMINI_API_KEY", ""),
        type="password",
    )

resumes = get_all_resumes()
if not resumes:
    st.info("Upload a resume on the main page first to generate interview prep.")
    st.stop()

resume_ids = [r["resume_id"] for r in resumes]
default_id = st.session_state.get("active_resume_id")
default_index = resume_ids.index(default_id) if default_id in resume_ids else 0

selected_resume_id = st.selectbox(
    "Select Resume",
    options=resume_ids,
    index=default_index,
    format_func=lambda rid: next(
        f"{r['original_filename']} (ID: {r['resume_id']})"
        for r in resumes
        if r["resume_id"] == rid
    ),
)

selected_resume = next(r for r in resumes if r["resume_id"] == selected_resume_id)
file_path = selected_resume["file_path"]

if not os.path.exists(file_path):
    st.error("Stored resume file not found on disk.")
    st.stop()

resume_text = extract_text(file_path)
cleaned_text = clean_text(resume_text)
extracted_data = get_extracted_data_by_resume_id(selected_resume_id)

if extracted_data:
    skills = extracted_data["skills"].split(", ") if extracted_data["skills"] else []
    education = extracted_data["education"].split(", ") if extracted_data["education"] else []
    experience = extracted_data["experience"].split(", ") if extracted_data["experience"] else []
    name = extracted_data["name"] or extract_name(resume_text)
    email = extracted_data["email"] or extract_email(resume_text)
    phone = extracted_data["phone"] or extract_phone(resume_text)
else:
    skills = extract_skills(cleaned_text)
    education = extract_education(cleaned_text)
    experience = extract_experience(cleaned_text)
    name = extract_name(resume_text)
    email = extract_email(resume_text)
    phone = extract_phone(resume_text)

candidate_profile = build_candidate_profile(
    name=name,
    email=email,
    phone=phone,
    skills=skills,
    education=education,
    experience=experience,
)

st.subheader("Preparation Mode")
prep_source = st.radio(
    "Choose what to tailor your interview prep against:",
    options=[
        "Resume Only (Auto-detect best-fit role)",
        "Paste a Job Description",
        "Select Active Recruiter Job",
    ],
    horizontal=True,
)

target_jd = ""
target_role_title = None

if prep_source == "Paste a Job Description":
    target_jd = st.text_area(
        "Job Description (optional)",
        height=180,
        placeholder="Paste the job description you are interviewing for...",
    )
elif prep_source == "Select Active Recruiter Job":
    active_jobs = get_all_jobs(status="Active")
    if active_jobs:
        job_id = st.selectbox(
            "Select Job Opening",
            options=[j["job_id"] for j in active_jobs],
            format_func=lambda jid: next(j["title"] for j in active_jobs if j["job_id"] == jid),
        )
        chosen_job = next(j for j in active_jobs if j["job_id"] == job_id)
        target_role_title = chosen_job["title"]
        target_jd = f"{chosen_job['title']}\n{chosen_job['description']}\n{chosen_job['required_skills']}"
    else:
        st.info("No active recruiter jobs found; falling back to auto-detected role.")

if not target_jd.strip():
    auto_result = evaluate_resume_without_jd(
        resume_text=resume_text,
        candidate_profile=candidate_profile,
        top_n=1,
    )
    if auto_result["best_match"]:
        target_role_title = auto_result["best_match"]["title"]
        st.info(
            f"Tailoring interview prep to your closest inferred role: **{target_role_title}** "
            f"(Hybrid Match: {auto_result['best_match']['hybrid_score']}%)"
        )

prep = generate_interview_prep(
    resume_text=resume_text,
    candidate_profile=candidate_profile,
    job_description=target_jd,
    role_title=target_role_title,
)

col1, col2 = st.columns(2)
with col1:
    st.markdown("**Focus Skills (On Your Resume)**")
    st.write(", ".join(s.title() for s in prep["focus_skills"]) or "None detected")
with col2:
    st.markdown("**Gap Skills (Prepare Concepts)**")
    st.write(", ".join(s.title() for s in prep["gap_skills"]) or "None")


def _render_question_section(section_title, questions, section_key):
    st.subheader(section_title)
    if not questions:
        st.info("No questions needed for this section.")
        return

    for idx, q in enumerate(questions):
        with st.expander(f"Q{idx + 1}: [{q['focus']}] {q['question']}", expanded=(idx == 0)):
            st.caption(f"Why interviewers ask this: {q['why_asked']}")
            st.markdown("**Key Talking Points:**")
            for point in q["talking_points"]:
                st.write("•", point)

            answer_key = f"practice_{selected_resume_id}_{section_key}_{idx}"
            user_answer = st.text_area(
                "Draft your practice answer:",
                key=answer_key,
                height=100,
                placeholder="Write a brief STAR or technical response to check coverage...",
            )
            if user_answer.strip():
                eval_result = evaluate_practice_answer(
                    q["question"],
                    user_answer,
                    expected_points=q["talking_points"],
                )
                st.metric("Practice Answer Readiness", f"{eval_result['score']}/100")
                for tip in eval_result["feedback"]:
                    st.write("•", tip)


_render_question_section("1. Technical Questions (Your Skills)", prep["technical_questions"], "tech")
_render_question_section("2. Skill-Gap Readiness Questions", prep["gap_questions"], "gap")
_render_question_section("3. Resume & Project Deep-Dive", prep["resume_deep_dive"], "deep")
_render_question_section("4. Behavioral & Role-Fit (STAR)", prep["behavioral_questions"], "behav")

if use_ai_prep:
    st.divider()
    st.subheader("AI-Tailored Mock Interview Guide (Gemini)")
    ai_prep = generate_ai_interview_prep(
        resume_text=resume_text,
        job_description=target_jd,
        matched_skills=prep["focus_skills"],
        missing_skills=prep["gap_skills"],
        api_key=gemini_api_key,
    )
    if ai_prep["source"] == "gemini":
        st.markdown(ai_prep["ai_text"])
    else:
        st.warning(ai_prep["error"])
