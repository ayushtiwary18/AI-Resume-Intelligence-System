import os
import uuid
import streamlit as st

from ats.auto_matcher import evaluate_resume_without_jd
from ats.hybrid_matcher import calculate_hybrid_match_score
from ats.jd_analyzer import extract_jd_skills
from ats.jd_skill_importance import analyze_skill_importance
from ats.recommendations import generate_recommendations
from ats.relevant_resume_text import build_relevant_resume_text
from ats.resume_improver import (
    audit_resume_structure,
    generate_ai_resume_suggestions,
    generate_improvement_plan,
)
from ats.scorer import calculate_ats_score
from ats.semantic_matcher import calculate_semantic_similarity
from ats.skill_gap_analyzer import analyze_skill_gap
from ats.skill_normalizer import normalize_skills
from ats.skill_taxonomy import categorize_skills
from database.operations import (
    delete_resume,
    get_all_resumes,
    get_ats_analyses_by_resume_id,
    get_existing_ats_analysis,
    get_extracted_data_by_resume_id,
    get_resume_by_hash,
    save_ats_analysis,
    save_extracted_data,
    save_resume,
)
from database.schema import create_tables
from feature_engineering.profile_builder import build_candidate_profile
from ml_models.gemini_config import render_gemini_sidebar
from ml_models.semantic_model import calculate_ml_similarity
from preprocessing.cleaner import clean_text
from resume_parser.education_extractor import extract_education
from resume_parser.experience_extractor import extract_experience
from resume_parser.extractor import extract_text
from resume_parser.file_hash import calculate_file_hash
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
    render_suggestion_card,
)


st.set_page_config(
    page_title="AI Resume Intelligence System",
    page_icon="📄",
    layout="wide",
)

create_tables()
inject_custom_css()
init_auth_state()

if not is_authenticated_or_guest():
    render_auth_gate()
    st.stop()

current_user_id = get_current_user_id()

if "active_resume_id" not in st.session_state:
    st.session_state.active_resume_id = None
if "ats_results_by_resume" not in st.session_state:
    st.session_state.ats_results_by_resume = {}
if "auto_results_by_resume" not in st.session_state:
    st.session_state.auto_results_by_resume = {}
if "ai_rewrite_by_resume" not in st.session_state:
    st.session_state.ai_rewrite_by_resume = {}


@st.cache_data(show_spinner=False)
def _cached_extract_text(resume_id, file_path):
    """Extract PDF text once per stored resume ID and file path."""
    return extract_text(file_path)


def _handle_upload(uploaded_file, user_id):
    """Validate, deduplicate, save, and extract data for an uploaded PDF resume."""
    upload_folder = "uploads/resumes"
    os.makedirs(upload_folder, exist_ok=True)

    file_bytes = uploaded_file.getvalue()
    file_hash = calculate_file_hash(file_bytes)
    existing_resume = get_resume_by_hash(file_hash, user_id=user_id)
    is_new_resume = existing_resume is None

    if existing_resume:
        resume_id = existing_resume["resume_id"]
        file_path = existing_resume["file_path"]
        st.sidebar.info("This resume is already stored; activated existing record.")
    else:
        unique_filename = f"{uuid.uuid4()}.pdf"
        file_path = os.path.join(upload_folder, unique_filename)
        with open(file_path, "wb") as f:
            f.write(file_bytes)

    try:
        resume_text = extract_text(file_path)
    except Exception as error:
        if is_new_resume and os.path.exists(file_path):
            os.remove(file_path)
        st.sidebar.error(f"Unable to process PDF: {error}")
        return

    if not resume_text or not resume_text.strip():
        if is_new_resume and os.path.exists(file_path):
            os.remove(file_path)
        st.sidebar.error("No readable text found. Please upload a text-based PDF.")
        return

    if is_new_resume:
        resume_id = save_resume(
            uploaded_file.name,
            unique_filename,
            file_path,
            file_hash,
            user_id=user_id,
        )
        st.sidebar.success("Resume uploaded and saved!")

    st.session_state.active_resume_id = resume_id

    if not get_extracted_data_by_resume_id(resume_id):
        cleaned_text = clean_text(resume_text)
        save_extracted_data(
            resume_id,
            extract_name(resume_text),
            extract_email(resume_text),
            extract_phone(resume_text),
            extract_skills(cleaned_text),
            extract_education(cleaned_text),
            extract_experience(cleaned_text),
        )


def _render_onboarding():
    """Render an inviting empty state when no resumes are stored yet."""
    render_hero(
        "AI Resume Intelligence System",
        "Check your ATS score with or without a job description, get prioritized resume edits, and prepare for interviews.",
        badge_text="Upload a PDF resume in the sidebar to begin",
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        with st.container(border=True):
            st.markdown("#### 1. Two-Mode ATS Check")
            st.write(
                "Compare your resume against a pasted job description, or run "
                "**Auto-ATS** using your summary and skills against benchmark roles."
            )
    with col2:
        with st.container(border=True):
            st.markdown("#### 2. Actionable Resume Fixes")
            st.write(
                "Audit missing sections, quantified metrics, weak phrases, and "
                "high-priority skill gaps — with optional Gemini AI rewrites."
            )
    with col3:
        with st.container(border=True):
            st.markdown("#### 3. Interview Prep Coach")
            st.write(
                "Switch to **Interview Prep Coach** in the sidebar for targeted "
                "technical, project deep-dive, and STAR behavioral practice."
            )


# --- Sidebar: Navigation, Account, Resume Workspace, Gemini Settings ---
render_sidebar_navigation()
render_sidebar_account()

with st.sidebar:
    st.markdown("### Resume Workspace")
    uploaded_file = st.file_uploader(
        "Upload Resume (PDF)",
        type=["pdf"],
        key="sidebar_pdf_uploader",
    )
    if uploaded_file is not None:
        upload_sig = f"{current_user_id}:{uploaded_file.name}:{uploaded_file.size}"
        if st.session_state.get("last_processed_upload") != upload_sig:
            st.session_state["last_processed_upload"] = upload_sig
            _handle_upload(uploaded_file, current_user_id)

stored_resumes = get_all_resumes(user_id=current_user_id)

if stored_resumes and st.session_state.active_resume_id is None:
    for candidate_resume in stored_resumes:
        if os.path.exists(candidate_resume["file_path"]):
            st.session_state.active_resume_id = candidate_resume["resume_id"]
            break

with st.sidebar:
    if stored_resumes:
        resume_map = {r["resume_id"]: r for r in stored_resumes}
        resume_ids = list(resume_map.keys())
        default_idx = (
            resume_ids.index(st.session_state.active_resume_id)
            if st.session_state.active_resume_id in resume_ids
            else 0
        )

        selected_resume_id = st.selectbox(
            "Stored Resumes",
            options=resume_ids,
            index=default_idx,
            format_func=lambda rid: f"{resume_map[rid]['original_filename']} (ID: {rid})",
        )

        sb_col1, sb_col2 = st.columns(2)
        with sb_col1:
            if st.button("Activate", use_container_width=True):
                if os.path.exists(resume_map[selected_resume_id]["file_path"]):
                    st.session_state.active_resume_id = selected_resume_id
                    st.rerun()
                else:
                    st.error("File not found.")
        with sb_col2:
            if st.button("Delete", use_container_width=True):
                if delete_resume(selected_resume_id, user_id=current_user_id):
                    if st.session_state.active_resume_id == selected_resume_id:
                        st.session_state.active_resume_id = None
                    st.session_state.ats_results_by_resume.pop(selected_resume_id, None)
                    st.session_state.auto_results_by_resume.pop(selected_resume_id, None)
                    st.session_state.ai_rewrite_by_resume.pop(selected_resume_id, None)
                    st.rerun()
                else:
                    st.error("Delete failed.")
    else:
        st.caption("No resumes stored yet.")

    st.divider()

use_ai_suggestions, gemini_api_key = render_gemini_sidebar(
    toggle_label="Enable AI Rewrite Suggestions (Gemini)",
    toggle_key="enable_ai_resume_rewrites",
    help_text="Uses Gemini when a key is configured; otherwise falls back to local deterministic suggestions.",
    section_title="AI Coaching Settings",
)

# --- Main Workspace ---
active_resume_id = st.session_state.active_resume_id
active_resume = next(
    (r for r in stored_resumes if r["resume_id"] == active_resume_id),
    None,
)

if not active_resume:
    _render_onboarding()
    st.stop()

active_file_path = active_resume["file_path"]
if not os.path.exists(active_file_path):
    st.error("Selected resume file is missing from disk. Please re-upload it.")
    st.stop()

active_resume_text = _cached_extract_text(active_resume_id, active_file_path)
if not active_resume_text or not active_resume_text.strip():
    st.error("No readable text found in this PDF. It may be scanned.")
    st.stop()

active_cleaned_text = clean_text(active_resume_text)
extracted_data = get_extracted_data_by_resume_id(active_resume_id)

if extracted_data:
    raw_skills = extracted_data["skills"].split(", ") if extracted_data["skills"] else []
    raw_education = extracted_data["education"].split(", ") if extracted_data["education"] else []
    raw_experience = extracted_data["experience"].split(", ") if extracted_data["experience"] else []
    active_name = extracted_data["name"] or extract_name(active_resume_text)
    active_email = extracted_data["email"] or extract_email(active_resume_text)
    active_phone = extracted_data["phone"] or extract_phone(active_resume_text)
else:
    raw_skills = extract_skills(active_cleaned_text)
    raw_education = extract_education(active_cleaned_text)
    raw_experience = extract_experience(active_cleaned_text)
    active_name = extract_name(active_resume_text)
    active_email = extract_email(active_resume_text)
    active_phone = extract_phone(active_resume_text)

candidate_profile = build_candidate_profile(
    name=active_name,
    email=active_email,
    phone=active_phone,
    skills=raw_skills,
    education=raw_education,
    experience=raw_experience,
)

active_name = candidate_profile["name"]
active_email = candidate_profile["email"]
active_phone = candidate_profile["phone"]
active_skills = candidate_profile["skills"]
active_education = candidate_profile["education"]
active_experience = candidate_profile["experience"]
resume_skill_categories = candidate_profile["skill_categories"]

general_audit = audit_resume_structure(active_resume_text, candidate_profile)
analysis_history = get_ats_analyses_by_resume_id(active_resume_id)

# --- Hero & KPI Summary Strip ---
candidate_label = active_name or active_resume["original_filename"]
render_hero(
    "AI Resume Intelligence System",
    "Analyze ATS compatibility, fix resume weak spots, and practice tailored interview questions.",
    badge_text=f"Active Candidate: {candidate_label}  •  File: {active_resume['original_filename']}",
)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Readiness Score", f"{general_audit['readiness_score']}/100")
kpi2.metric("Detected Skills", len(active_skills))
kpi3.metric("Education Signals", len(active_education))
kpi4.metric("Saved ATS Runs", len(analysis_history))

tab_matcher, tab_improvements, tab_profile, tab_history = st.tabs(
    [
        "🎯 ATS Matcher",
        "🛠️ Resume Improvements",
        "👤 Parsed Profile",
        "📜 ATS History",
    ]
)

# ==============================================================================
# TAB 1: ATS MATCHER (Two Modes: With JD vs. Auto-ATS Without JD)
# ==============================================================================
with tab_matcher:
    ats_mode = st.radio(
        "Evaluation Mode",
        options=[
            "With Job Description",
            "Auto-ATS (Without Job Description)",
        ],
        horizontal=True,
    )

    if ats_mode == "Auto-ATS (Without Job Description)":
        st.caption(
            "Automatically evaluates your resume readiness and matches your summary "
            "and skills against benchmark roles."
        )

        if st.button("Run Auto-ATS Evaluation", type="primary"):
            with st.spinner("Matching resume against benchmark roles..."):
                st.session_state.auto_results_by_resume[active_resume_id] = (
                    evaluate_resume_without_jd(
                        resume_text=active_resume_text,
                        candidate_profile=candidate_profile,
                    )
                )

        auto_result = st.session_state.auto_results_by_resume.get(active_resume_id)
        if auto_result:
            best_match = auto_result["best_match"]

            acol1, acol2, acol3, acol4 = st.columns(4)
            acol1.metric("Auto-ATS Overall", f"{auto_result['overall_auto_ats_score']}%")
            acol2.metric("Resume Readiness", f"{auto_result['readiness_score']}/100")
            acol3.metric("Best-Fit Role", best_match["title"] if best_match else "N/A")
            acol4.metric(
                "Best-Fit Hybrid Match",
                f"{best_match['hybrid_score']}%" if best_match else "0%",
            )

            if auto_result["resume_summary_excerpt"]:
                with st.container(border=True):
                    st.markdown("**Detected Resume Summary / Opening Focus**")
                    st.write(auto_result["resume_summary_excerpt"])

            st.markdown("#### Top Matching Roles")
            for rank, role in enumerate(auto_result["top_matches"], start=1):
                with st.expander(
                    f"#{rank} {role['title']} ({role['source']}) — Hybrid Match: {role['hybrid_score']}%",
                    expanded=(rank == 1),
                ):
                    rcol1, rcol2, rcol3 = st.columns(3)
                    rcol1.metric("Skill ATS Score", f"{role['ats_score']}%")
                    rcol2.metric("TF-IDF Similarity", f"{role['semantic_similarity']}%")
                    rcol3.metric("Hybrid Score", f"{role['hybrid_score']}%")

                    c_match, c_miss = st.columns(2)
                    with c_match:
                        st.markdown("**Matched Skills**")
                        render_skill_chips(role["matched_skills"], variant="matched")
                    with c_miss:
                        st.markdown("**Missing Skills**")
                        render_skill_chips(role["missing_skills"], variant="missing")

            st.info(
                "Open the **Resume Improvements** tab for edits tailored to your best-fit role, "
                "or switch to **Interview Prep Coach** in the sidebar."
            )
    else:
        job_description = st.text_area(
            "Paste Job Description",
            height=210,
            placeholder=(
                "Example: We are looking for a Data Scientist with Python, SQL, "
                "Pandas, Scikit-learn, and Machine Learning experience..."
            ),
        )

        if st.button(
            "Analyze Resume Against Job Description",
            type="primary",
            disabled=not bool(job_description.strip()),
        ):
            with st.spinner("Running ATS, skill-gap, and semantic analysis..."):
                existing_analysis = get_existing_ats_analysis(
                    active_resume_id,
                    job_description,
                )
                required_skills = normalize_skills(extract_jd_skills(job_description))
                jd_skill_categories = categorize_skills(required_skills)
                skill_importance = (
                    analyze_skill_importance(job_description, required_skills)
                    if required_skills
                    else {}
                )
                relevant_resume_text = build_relevant_resume_text(
                    active_resume_text,
                    active_skills,
                    active_education,
                    active_experience,
                )
                semantic_similarity = calculate_semantic_similarity(
                    relevant_resume_text,
                    job_description,
                )

                if existing_analysis:
                    score = existing_analysis["ats_score"]
                    matched_skills = (
                        existing_analysis["matched_skills"].split(", ")
                        if existing_analysis["matched_skills"]
                        else []
                    )
                    missing_skills = (
                        existing_analysis["missing_skills"].split(", ")
                        if existing_analysis["missing_skills"]
                        else []
                    )
                    status_msg = ("info", "Loaded existing ATS analysis for this job description.")
                else:
                    score, matched_skills, missing_skills = calculate_ats_score(
                        active_skills,
                        required_skills,
                    )
                    save_ats_analysis(
                        active_resume_id,
                        job_description,
                        score,
                        matched_skills,
                        missing_skills,
                    )
                    status_msg = ("success", "New ATS analysis saved to database.")

                hybrid_score = calculate_hybrid_match_score(score, semantic_similarity)
                skill_gap = analyze_skill_gap(active_skills, required_skills)
                recommendations = generate_recommendations(score, matched_skills, missing_skills)

                ml_error = None
                try:
                    ml_semantic_similarity = calculate_ml_similarity(
                        relevant_resume_text,
                        job_description,
                    )
                except Exception as error:
                    ml_semantic_similarity = None
                    ml_error = str(error)

                improvement_plan = generate_improvement_plan(
                    resume_text=active_resume_text,
                    candidate_profile=candidate_profile,
                    job_description=job_description,
                    ats_score=score,
                    matched_skills=matched_skills,
                    missing_skills=missing_skills,
                    skill_importance=skill_importance,
                    semantic_similarity=semantic_similarity,
                )

                st.session_state.ats_results_by_resume[active_resume_id] = {
                    "status_msg": status_msg,
                    "job_description": job_description,
                    "required_skills": required_skills,
                    "jd_skill_categories": jd_skill_categories,
                    "skill_importance": skill_importance,
                    "score": score,
                    "hybrid_score": hybrid_score,
                    "semantic_similarity": semantic_similarity,
                    "ml_semantic_similarity": ml_semantic_similarity,
                    "ml_error": ml_error,
                    "skill_gap": skill_gap,
                    "matched_skills": matched_skills,
                    "missing_skills": missing_skills,
                    "recommendations": recommendations,
                    "improvement_plan": improvement_plan,
                }

        jd_res = st.session_state.ats_results_by_resume.get(active_resume_id)
        if jd_res:
            kind, msg = jd_res["status_msg"]
            getattr(st, kind)(msg)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("ATS Match Score", f"{jd_res['score']}%")
            m2.metric("Hybrid Match Score", f"{jd_res['hybrid_score']}%")
            m3.metric("TF-IDF Similarity", f"{jd_res['semantic_similarity']}%")
            m4.metric(
                "MiniLM (Experimental)",
                f"{jd_res['ml_semantic_similarity']}%"
                if jd_res["ml_semantic_similarity"] is not None
                else "Unavailable",
            )

            if jd_res["ml_error"]:
                st.caption(f"MiniLM unavailable ({jd_res['ml_error']}).")
            else:
                st.caption(
                    "MiniLM is experimental and does not affect the ATS or Hybrid Match Score."
                )

            st.progress(
                min(1.0, max(0.0, float(jd_res["score"]) / 100.0)),
                text=f"Weighted Skill ATS Match: {jd_res['score']}%",
            )

            col_matched, col_missing = st.columns(2)
            with col_matched:
                with st.container(border=True):
                    st.markdown(f"**Matched Skills ({len(jd_res['matched_skills'])})**")
                    render_skill_chips(
                        jd_res["matched_skills"],
                        variant="matched",
                        empty_message="No matching skills found.",
                    )
            with col_missing:
                with st.container(border=True):
                    st.markdown(f"**Missing Skills ({len(jd_res['missing_skills'])})**")
                    render_skill_chips(
                        jd_res["missing_skills"],
                        variant="missing",
                        empty_message="No missing skills!",
                    )

            with st.expander("JD Skill Importance & Category Breakdown", expanded=False):
                if jd_res["required_skills"]:
                    for skill in jd_res["required_skills"]:
                        skill_data = jd_res["skill_importance"].get(skill.lower(), {})
                        count = skill_data.get("count", 0)
                        importance = skill_data.get("importance", "Normal")
                        st.write(f"• **{skill.title()}** — {importance} Importance ({count}x)")
                else:
                    st.warning("No recognized skills found in this job description.")

                st.divider()
                if jd_res["jd_skill_categories"]:
                    for category, skills_in_cat in jd_res["jd_skill_categories"].items():
                        st.write(
                            f"**{category.title()}**: "
                            f"{', '.join(s.title() for s in skills_in_cat)}"
                        )

            st.markdown("#### Quick Takeaways")
            for rec in jd_res["recommendations"]:
                st.write("•", rec)

# ==============================================================================
# TAB 2: RESUME IMPROVEMENTS
# ==============================================================================
with tab_improvements:
    active_jd_res = st.session_state.ats_results_by_resume.get(active_resume_id)
    active_auto_res = st.session_state.auto_results_by_resume.get(active_resume_id)

    if active_jd_res:
        plan = active_jd_res["improvement_plan"]
        plan_context = "Tailored to your latest Job Description analysis"
        plan_jd = active_jd_res["job_description"]
        plan_matched = active_jd_res["matched_skills"]
        plan_missing = active_jd_res["missing_skills"]
    elif active_auto_res and active_auto_res.get("best_match"):
        plan = active_auto_res["improvement_plan"]
        plan_context = f"Tailored to Auto-ATS best-fit role: {active_auto_res['best_match']['title']}"
        plan_jd = active_auto_res["best_match"]["description"]
        plan_matched = active_auto_res["best_match"]["matched_skills"]
        plan_missing = active_auto_res["best_match"]["missing_skills"]
    else:
        plan = generate_improvement_plan(
            resume_text=active_resume_text,
            candidate_profile=candidate_profile,
        )
        plan_context = "General ATS readiness audit (run ATS Matcher for role-specific edits)"
        plan_jd = None
        plan_matched = active_skills
        plan_missing = []

    audit = plan["audit"]
    st.caption(plan_context)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Readiness Score", f"{audit['readiness_score']}/100")
    c2.metric("Word Count", audit["word_count"])
    c3.metric("Quantified Metrics", audit["metrics_count"])
    c4.metric("Action Verbs", audit["action_verbs_count"])

    sec1, sec2 = st.columns(2)
    with sec1:
        with st.container(border=True):
            st.markdown("**Detected Standard Sections**")
            render_skill_chips(audit["present_sections"], variant="matched", empty_message="None detected")
    with sec2:
        with st.container(border=True):
            st.markdown("**Missing Standard Sections**")
            render_skill_chips(audit["missing_sections"], variant="missing", empty_message="All core sections present")

    st.markdown("#### Prioritized Changes to Make")
    if plan["suggestions"]:
        for item in plan["suggestions"]:
            render_suggestion_card(item)
    else:
        st.success("Your resume structure looks solid — no major structural issues found.")

    st.markdown("#### Suggested Resume Summary Draft")
    st.code(plan["suggested_summary"], language=None, wrap_lines=True)

    if use_ai_suggestions:
        st.divider()
        st.markdown("#### Gemini AI Rewrite Coach")
        if st.button("Generate AI Rewrite Suggestions", type="primary", key=f"btn_ai_rewrite_{active_resume_id}"):
            with st.spinner("Generating tailored resume rewrites with Gemini..."):
                st.session_state.ai_rewrite_by_resume[active_resume_id] = (
                    generate_ai_resume_suggestions(
                        resume_text=active_resume_text,
                        job_description=plan_jd,
                        matched_skills=plan_matched,
                        missing_skills=plan_missing,
                        audit_result=audit,
                        api_key=gemini_api_key,
                    )
                )

        ai_result = st.session_state.ai_rewrite_by_resume.get(active_resume_id)
        if ai_result:
            if ai_result["source"] == "gemini":
                with st.container(border=True):
                    st.markdown(ai_result["ai_text"])
            else:
                st.warning(ai_result["error"])

# ==============================================================================
# TAB 3: PARSED PROFILE
# ==============================================================================
with tab_profile:
    p1, p2, p3 = st.columns(3)
    with p1:
        with st.container(border=True):
            st.markdown("**Name**")
            st.write(active_name or "Not found")
    with p2:
        with st.container(border=True):
            st.markdown("**Email**")
            st.write(active_email or "Not found")
    with p3:
        with st.container(border=True):
            st.markdown("**Phone**")
            st.write(active_phone or "Not found")

    edu_col, exp_col = st.columns(2)
    with edu_col:
        with st.container(border=True):
            st.markdown("**Education**")
            render_skill_chips(
                [deg.upper() for deg in active_education],
                variant="neutral",
                empty_message="No education details detected.",
            )
    with exp_col:
        with st.container(border=True):
            st.markdown("**Experience Signals**")
            render_skill_chips(
                active_experience,
                variant="neutral",
                empty_message="No explicit experience duration detected.",
            )

    with st.container(border=True):
        st.markdown("**Skills by Category**")
        if resume_skill_categories:
            for category, skills_in_cat in resume_skill_categories.items():
                st.markdown(f"**{category.title()}**")
                render_skill_chips(skills_in_cat, variant="neutral")
        else:
            st.caption("No skills detected.")

    with st.expander("View Raw & Cleaned Resume Text", expanded=False):
        raw_tab, clean_tab = st.tabs(["Extracted Text", "Cleaned Text"])
        with raw_tab:
            st.text_area("Extracted Content", active_resume_text, height=280, label_visibility="collapsed")
        with clean_tab:
            st.text_area("Cleaned Content", active_cleaned_text, height=280, label_visibility="collapsed")

# ==============================================================================
# TAB 4: ATS HISTORY
# ==============================================================================
with tab_history:
    if analysis_history:
        for analysis in analysis_history:
            with st.container(border=True):
                h1, h2 = st.columns([1, 3])
                with h1:
                    st.metric(f"Run #{analysis['analysis_id']}", f"{analysis['ats_score']}%")
                    st.caption(f"Analyzed: {analysis['analysis_time']}")
                with h2:
                    matched_list = (
                        analysis["matched_skills"].split(", ")
                        if analysis["matched_skills"]
                        else []
                    )
                    missing_list = (
                        analysis["missing_skills"].split(", ")
                        if analysis["missing_skills"]
                        else []
                    )
                    st.markdown("**Matched Skills**")
                    render_skill_chips(matched_list, variant="matched", empty_message="None")
                    st.markdown("**Missing Skills**")
                    render_skill_chips(missing_list, variant="missing", empty_message="None")
    else:
        st.info("No ATS analyses saved for this resume yet. Run a check in the **ATS Matcher** tab.")
