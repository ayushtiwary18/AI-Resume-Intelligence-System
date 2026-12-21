import os
import streamlit as st

from database.operations import get_all_resumes, get_extracted_data_by_resume_id
from database.schema import create_tables
from feature_engineering.profile_builder import build_candidate_profile
from ml_models.gemini_config import get_gemini_api_key
from preprocessing.cleaner import clean_text
from resume_parser.education_extractor import extract_education
from resume_parser.experience_extractor import extract_experience
from resume_parser.extractor import extract_text
from resume_parser.info_extractor import extract_email, extract_name, extract_phone
from resume_parser.skill_extractor import extract_skills
from ui.auth_ui import (
    clear_user_session,
    get_current_user,
    init_auth_state,
    show_login_dialog,
)
from ui.components import inject_custom_css, render_footer, render_navbar
from ui.interview_prep_view import (
    render_interview_prep_preview,
    render_interview_prep_view,
)


st.set_page_config(
    page_title="Interview Prep Coach — ResumeAI",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="collapsed",
)

create_tables()
inject_custom_css()
init_auth_state()

gemini_api_key = get_gemini_api_key()
current_user = get_current_user()

render_navbar(
    active_page="interview",
    user=current_user,
    on_navigate=lambda target: (
        st.session_state.__setitem__("nav_page", target),
        st.switch_page("app.py"),
    ),
    on_logout=lambda: (clear_user_session(redirect_page="home"), st.rerun()),
)

if not current_user:
    render_interview_prep_preview(
        on_require_login=lambda msg: show_login_dialog(
            message=msg,
            target_page="interview",
        )
    )
    render_footer()
    st.stop()

resumes = get_all_resumes(user_id=current_user["user_id"])
if not resumes:
    st.info("Upload a resume in **ATS Analyzer** first to generate interview prep.")
    render_footer()
    st.stop()

resume_map = {r["resume_id"]: r for r in resumes}
resume_ids = list(resume_map.keys())
default_id = st.session_state.get("active_resume_id")
default_index = resume_ids.index(default_id) if default_id in resume_ids else 0

selected_resume_id = st.selectbox(
    "Select Resume",
    options=resume_ids,
    index=default_index,
    format_func=lambda rid: f"{resume_map[rid]['original_filename']} (ID: {rid})",
)
st.session_state.active_resume_id = selected_resume_id
selected_resume = resume_map[selected_resume_id]

if not os.path.exists(selected_resume["file_path"]):
    st.error("Stored resume file not found on disk.")
    render_footer()
    st.stop()

resume_text = extract_text(selected_resume["file_path"])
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

render_interview_prep_view(
    resume_id=selected_resume_id,
    resume_filename=selected_resume["original_filename"],
    resume_text=resume_text,
    candidate_profile=candidate_profile,
    use_ai_prep=True,
    gemini_api_key=gemini_api_key,
)

render_footer()
