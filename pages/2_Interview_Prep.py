import os
import streamlit as st

from ats.auto_matcher import evaluate_resume_without_jd
from database.operations import get_all_resumes, get_extracted_data_by_resume_id
from database.schema import create_tables
from feature_engineering.profile_builder import build_candidate_profile
from interview_prep.question_generator import (
    evaluate_practice_answer,
    evaluate_practice_answer_with_ai,
    generate_ai_interview_prep,
    generate_interview_prep,
)
from ml_models.gemini_config import render_gemini_sidebar
from preprocessing.cleaner import clean_text
from resume_parser.education_extractor import extract_education
from resume_parser.experience_extractor import extract_experience
from resume_parser.extractor import extract_text
from resume_parser.info_extractor import extract_email, extract_name, extract_phone
from resume_parser.skill_extractor import extract_skills
from ui.auth_ui import (
    get_current_user_id,
    init_auth_state,
    is_authenticated_or_guest,
    render_auth_gate,
    render_sidebar_account,
)
from ui.components import (
    inject_custom_css,
    render_hero,
    render_sidebar_navigation,
    render_skill_chips,
)


st.set_page_config(
    page_title="Interview Prep Coach",
    page_icon="🎤",
    layout="wide",
)

create_tables()
inject_custom_css()
init_auth_state()

if not is_authenticated_or_guest():
    render_auth_gate()
    st.stop()

current_user_id = get_current_user_id()

if "ai_prep_by_resume" not in st.session_state:
    st.session_state.ai_prep_by_resume = {}


@st.cache_data(show_spinner=False)
def _cached_extract_text(resume_id, file_path):
    """Extract PDF text once per stored resume ID and file path."""
    return extract_text(file_path)


render_sidebar_navigation()
render_sidebar_account()

resumes = get_all_resumes(user_id=current_user_id)
if not resumes:
    use_ai_prep, gemini_api_key = render_gemini_sidebar(
        toggle_label="Enable AI Interview Coach (Gemini)",
        toggle_key="enable_ai_interview_prep",
        help_text="Uses Gemini when a key is configured; otherwise uses deterministic local questions.",
        section_title="AI Interview Coach",
    )
    render_hero(
        "Interview Preparation Coach",
        "Practice tailored technical, project deep-dive, skill-gap, and behavioral questions grounded in your resume.",
        badge_text="No resume uploaded yet",
    )
    st.info("Upload a resume in **ATS Analyzer & Resume Coach** (sidebar) first to generate interview prep.")
    st.stop()

with st.sidebar:
    st.markdown("### Active Resume")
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
    st.divider()

use_ai_prep, gemini_api_key = render_gemini_sidebar(
    toggle_label="Enable AI Interview Coach (Gemini)",
    toggle_key="enable_ai_interview_prep",
    help_text="Uses Gemini when a key is configured; otherwise uses deterministic local questions.",
    section_title="AI Interview Coach",
)

selected_resume = resume_map[selected_resume_id]
file_path = selected_resume["file_path"]

if not os.path.exists(file_path):
    st.error("Stored resume file not found on disk.")
    st.stop()

resume_text = _cached_extract_text(selected_resume_id, file_path)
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

# --- Hero & Preparation Mode ---
candidate_label = candidate_profile["name"] or selected_resume["original_filename"]
render_hero(
    "Interview Preparation Coach",
    "Practice targeted technical, skill-gap, resume deep-dive, and behavioral STAR questions.",
    badge_text=f"Candidate: {candidate_label}  •  Resume: {selected_resume['original_filename']}",
)

prep_source = st.radio(
    "Preparation Mode",
    options=[
        "Resume Only (Auto-detect best-fit role)",
        "Paste a Job Description",
    ],
    horizontal=True,
)

target_jd = ""
target_role_title = None

if prep_source == "Paste a Job Description":
    target_jd = st.text_area(
        "Target Job Description",
        height=170,
        placeholder="Paste the job description you are interviewing for...",
    )

if not target_jd.strip():
    auto_result = evaluate_resume_without_jd(
        resume_text=resume_text,
        candidate_profile=candidate_profile,
        top_n=1,
    )
    if auto_result["best_match"]:
        target_role_title = auto_result["best_match"]["title"]
        st.info(
            f"Auto-tailoring prep to your closest role: **{target_role_title}** "
            f"(Hybrid Match: {auto_result['best_match']['hybrid_score']}%)"
        )

prep = generate_interview_prep(
    resume_text=resume_text,
    candidate_profile=candidate_profile,
    job_description=target_jd,
    role_title=target_role_title,
)

skill_col1, skill_col2 = st.columns(2)
with skill_col1:
    with st.container(border=True):
        st.markdown(f"**Focus Skills (Your Strengths — {len(prep['focus_skills'])})**")
        render_skill_chips(
            prep["focus_skills"],
            variant="matched",
            empty_message="No recognized resume skills detected.",
        )
with skill_col2:
    with st.container(border=True):
        st.markdown(f"**Gap Skills (Concepts to Prepare — {len(prep['gap_skills'])})**")
        render_skill_chips(
            prep["gap_skills"],
            variant="missing",
            empty_message="No skill gaps identified.",
        )


def _render_question_list(questions, section_key, empty_text):
    if not questions:
        st.info(empty_text)
        return

    for idx, q in enumerate(questions):
        with st.container(border=True):
            st.markdown(f"**Q{idx + 1} · {q['focus']}**")
            st.markdown(f"##### {q['question']}")
            st.caption(f"Why interviewers ask this: {q['why_asked']}")

            with st.expander("Key Talking Points & Practice Box", expanded=(idx == 0)):
                for point in q["talking_points"]:
                    st.write("•", point)

                answer_key = f"practice_{selected_resume_id}_{section_key}_{idx}"
                user_answer = st.text_area(
                    "Draft your practice answer:",
                    key=answer_key,
                    height=105,
                    placeholder="Write a concise STAR or technical response to check coverage...",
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

                    if use_ai_prep and st.button(
                        "Get Gemini Feedback on This Answer",
                        key=f"ai_fb_{selected_resume_id}_{section_key}_{idx}",
                    ):
                        with st.spinner("Reviewing your answer with Gemini..."):
                            ai_fb = evaluate_practice_answer_with_ai(
                                q["question"],
                                user_answer,
                                expected_points=q["talking_points"],
                                api_key=gemini_api_key,
                            )
                        if ai_fb["source"] == "gemini":
                            st.markdown(ai_fb["ai_text"])
                        else:
                            st.warning(ai_fb["error"])


tab_tech, tab_gap, tab_deep, tab_behav, tab_ai = st.tabs(
    [
        f"💻 Technical ({len(prep['technical_questions'])})",
        f"🧩 Skill Gaps ({len(prep['gap_questions'])})",
        f"📌 Resume Deep-Dive ({len(prep['resume_deep_dive'])})",
        f"🗣️ Behavioral STAR ({len(prep['behavioral_questions'])})",
        "✨ AI Mock Guide",
    ]
)

with tab_tech:
    _render_question_list(
        prep["technical_questions"],
        "tech",
        "Add technical skills to your resume to unlock targeted skill questions.",
    )

with tab_gap:
    _render_question_list(
        prep["gap_questions"],
        "gap",
        "No missing JD skills detected — no gap-bridging questions needed.",
    )

with tab_deep:
    _render_question_list(
        prep["resume_deep_dive"],
        "deep",
        "Upload a detailed resume with projects or experience to generate deep-dive questions.",
    )

with tab_behav:
    _render_question_list(
        prep["behavioral_questions"],
        "behav",
        "No behavioral questions generated.",
    )

with tab_ai:
    if not use_ai_prep:
        st.info("Enable **AI Interview Coach (Gemini)** in the sidebar to generate a custom AI mock interview guide.")
    else:
        if st.button("Generate Custom AI Mock Interview Guide", type="primary", key=f"btn_ai_prep_{selected_resume_id}"):
            with st.spinner("Generating tailored mock interview questions with Gemini..."):
                st.session_state.ai_prep_by_resume[selected_resume_id] = (
                    generate_ai_interview_prep(
                        resume_text=resume_text,
                        job_description=target_jd,
                        matched_skills=prep["focus_skills"],
                        missing_skills=prep["gap_skills"],
                        api_key=gemini_api_key,
                    )
                )

        ai_prep = st.session_state.ai_prep_by_resume.get(selected_resume_id)
        if ai_prep:
            if ai_prep["source"] == "gemini":
                with st.container(border=True):
                    st.markdown(ai_prep["ai_text"])
            else:
                st.warning(ai_prep["error"])
