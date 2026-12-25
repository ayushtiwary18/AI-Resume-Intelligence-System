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
from ml_models.gemini_config import get_gemini_api_key
from ml_models.semantic_model import calculate_ml_similarity
from preprocessing.cleaner import clean_text
from resume_parser.education_extractor import extract_education
from resume_parser.experience_extractor import extract_experience
from resume_parser.extractor import extract_text
from resume_parser.file_hash import calculate_file_hash
from resume_parser.info_extractor import extract_email, extract_name, extract_phone
from resume_parser.skill_extractor import extract_skills
from ui.auth_ui import (
    clear_user_session,
    get_current_user,
    init_auth_state,
    render_auth_page,
    show_login_dialog,
)
from ui.components import (
    inject_custom_css,
    render_feature_card,
    render_footer,
    render_hero,
    render_navbar,
    render_skill_chips,
    render_suggestion_card,
)
from ui.interview_prep_view import (
    render_interview_prep_preview,
    render_interview_prep_view,
)


st.set_page_config(
    page_title="ResumeAI — AI Resume Intelligence System",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

create_tables()
inject_custom_css()
init_auth_state()

if "active_resume_id" not in st.session_state:
    st.session_state.active_resume_id = None
if "ats_results_by_resume" not in st.session_state:
    st.session_state.ats_results_by_resume = {}
if "auto_results_by_resume" not in st.session_state:
    st.session_state.auto_results_by_resume = {}
if "ai_rewrite_by_resume" not in st.session_state:
    st.session_state.ai_rewrite_by_resume = {}
if "ai_prep_by_resume" not in st.session_state:
    st.session_state.ai_prep_by_resume = {}

PROTECTED_PAGES = {
    "ats": "ATS Analyzer",
    "coach": "Resume Coach",
    "interview": "Interview Prep",
    "history": "Profile & History",
}


@st.cache_data(show_spinner=False)
def _cached_extract_text(resume_id, file_path):
    """Extract PDF text once per stored resume ID and file path."""
    return extract_text(file_path)


def _navigate(target_page):
    """Navigate cleanly between website pages."""
    st.session_state["nav_page"] = target_page
    st.rerun()


def _prompt_login(message, target_page):
    """Open the modal login dialog and remember which page to return to."""
    show_login_dialog(message=message, target_page=target_page)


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
        st.toast("Resume already exists — activated your stored copy.")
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
        st.error(f"Unable to process PDF: {error}")
        return

    if not resume_text or not resume_text.strip():
        if is_new_resume and os.path.exists(file_path):
            os.remove(file_path)
        st.error("No readable text found. Please upload a text-based PDF.")
        return

    if is_new_resume:
        resume_id = save_resume(
            uploaded_file.name,
            unique_filename,
            file_path,
            file_hash,
            user_id=user_id,
        )
        st.toast("Resume uploaded and analyzed!")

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


def _load_active_context(user_id):
    """Load stored resumes and parsed profile for the active resume."""
    stored_resumes = get_all_resumes(user_id=user_id)
    if stored_resumes and st.session_state.active_resume_id is None:
        for candidate_resume in stored_resumes:
            if os.path.exists(candidate_resume["file_path"]):
                st.session_state.active_resume_id = candidate_resume["resume_id"]
                break

    active_resume_id = st.session_state.active_resume_id
    active_resume = next(
        (r for r in stored_resumes if r["resume_id"] == active_resume_id),
        None,
    )
    if not active_resume:
        return stored_resumes, None, None, None, None

    file_path = active_resume["file_path"]
    if not os.path.exists(file_path):
        return stored_resumes, active_resume, "", "", None

    resume_text = _cached_extract_text(active_resume_id, file_path)
    cleaned_text = clean_text(resume_text)
    extracted_data = get_extracted_data_by_resume_id(active_resume_id)

    if extracted_data:
        raw_skills = extracted_data["skills"].split(", ") if extracted_data["skills"] else []
        raw_education = extracted_data["education"].split(", ") if extracted_data["education"] else []
        raw_experience = extracted_data["experience"].split(", ") if extracted_data["experience"] else []
        name = extracted_data["name"] or extract_name(resume_text)
        email = extracted_data["email"] or extract_email(resume_text)
        phone = extracted_data["phone"] or extract_phone(resume_text)
    else:
        raw_skills = extract_skills(cleaned_text)
        raw_education = extract_education(cleaned_text)
        raw_experience = extract_experience(cleaned_text)
        name = extract_name(resume_text)
        email = extract_email(resume_text)
        phone = extract_phone(resume_text)

    candidate_profile = build_candidate_profile(
        name=name,
        email=email,
        phone=phone,
        skills=raw_skills,
        education=raw_education,
        experience=raw_experience,
    )
    return stored_resumes, active_resume, resume_text, cleaned_text, candidate_profile


def _render_resume_toolbar(stored_resumes, user_id):
    """Render a compact horizontal resume selector / upload / delete bar."""
    with st.container(key="resume_toolbar"):
        cols = st.columns([1.2, 4.2, 1.4, 1.0], vertical_alignment="center")
        with cols[0]:
            st.markdown("**Active Resume**")

        with cols[1]:
            if stored_resumes:
                resume_map = {r["resume_id"]: r for r in stored_resumes}
                resume_ids = list(resume_map.keys())
                default_idx = (
                    resume_ids.index(st.session_state.active_resume_id)
                    if st.session_state.active_resume_id in resume_ids
                    else 0
                )
                picked_id = st.selectbox(
                    "Active Resume",
                    options=resume_ids,
                    index=default_idx,
                    format_func=lambda rid: f"{resume_map[rid]['original_filename']} (ID: {rid})",
                    label_visibility="collapsed",
                    key="toolbar_resume_select",
                )
                if picked_id != st.session_state.active_resume_id:
                    st.session_state.active_resume_id = picked_id
                    st.rerun()
            else:
                st.caption("No resumes uploaded yet — upload a PDF to get started.")

        with cols[2]:
            with st.popover("Upload PDF", use_container_width=True):
                uploaded = st.file_uploader(
                    "Choose a PDF resume",
                    type=["pdf"],
                    key="toolbar_pdf_uploader",
                )
                if uploaded is not None:
                    upload_sig = f"{user_id}:{uploaded.name}:{uploaded.size}"
                    if st.session_state.get("last_processed_upload") != upload_sig:
                        st.session_state["last_processed_upload"] = upload_sig
                        _handle_upload(uploaded, user_id)
                        st.rerun()

        with cols[3]:
            if st.button(
                "Delete",
                disabled=not bool(stored_resumes),
                use_container_width=True,
                key="toolbar_delete_btn",
            ):
                del_id = st.session_state.active_resume_id
                if del_id and delete_resume(del_id, user_id=user_id):
                    st.session_state.active_resume_id = None
                    st.session_state.ats_results_by_resume.pop(del_id, None)
                    st.session_state.auto_results_by_resume.pop(del_id, None)
                    st.session_state.ai_rewrite_by_resume.pop(del_id, None)
                    st.session_state.ai_prep_by_resume.pop(del_id, None)
                    st.rerun()


def _render_home(user):
    """Render the public website landing page."""
    render_hero(
        "Land more interviews with smarter ATS scoring.",
        "Upload your resume once to check ATS compatibility with or without a job description, "
        "get prioritized wording fixes, and practice tailored technical and behavioral interview questions.",
        badge_text="ResumeAI · Private Account-Based Workspace",
    )

    f1, f2, f3 = st.columns(3)
    with f1:
        render_feature_card(
            "🎯",
            "Two-Mode ATS Scoring",
            "Paste a target job description for exact weighted skill matching, or run Auto-ATS "
            "using your resume summary and skills against benchmark roles.",
        )
    with f2:
        render_feature_card(
            "🛠️",
            "Actionable Resume Coach",
            "Spot missing standard sections, weak phrasing, unquantified bullets, and priority "
            "keyword gaps — enhanced with optional Gemini AI rewrite coaching.",
        )
    with f3:
        render_feature_card(
            "🎤",
            "Interview Prep Coach",
            "Generate technical, skill-gap, resume deep-dive, and STAR behavioral questions "
            "with instant practice-answer scoring and optional AI feedback.",
        )

    st.markdown("<div style='height:1.25rem'></div>", unsafe_allow_html=True)
    _, cta_col, _ = st.columns([2, 1.6, 2])
    with cta_col:
        if user:
            if st.button("Open ATS Analyzer", type="primary", use_container_width=True, key="home_cta_open_ats"):
                _navigate("ats")
        else:
            if st.button("Get Started Free", type="primary", use_container_width=True, key="home_cta_get_started"):
                _navigate("signup")


def _render_upload_prompt():
    """Render clean prompt inside protected tabs when logged-in user has no resume yet."""
    with st.container(border=True):
        st.markdown("### Upload your first resume")
        st.write(
            "Click **Upload PDF** in the toolbar above to parse your resume and unlock "
            "ATS scoring, Resume Coach suggestions, and Interview Prep."
        )


def _render_ats_page(active_resume, resume_text, candidate_profile):
    """Render the ATS Analyzer view (With JD and Auto-ATS Without JD)."""
    active_resume_id = active_resume["resume_id"]
    active_skills = candidate_profile["skills"]
    active_education = candidate_profile["education"]
    active_experience = candidate_profile["experience"]

    general_audit = audit_resume_structure(resume_text, candidate_profile)
    analysis_history = get_ats_analyses_by_resume_id(active_resume_id)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Readiness Score", f"{general_audit['readiness_score']}/100")
    k2.metric("Detected Skills", len(active_skills))
    k3.metric("Education Signals", len(active_education))
    k4.metric("Saved ATS Runs", len(analysis_history))

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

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
            "and skills against benchmark job roles."
        )

        if st.button("Run Auto-ATS Evaluation", type="primary"):
            with st.spinner("Matching resume against benchmark roles..."):
                auto_result = evaluate_resume_without_jd(
                    resume_text=resume_text,
                    candidate_profile=candidate_profile,
                )
                best_match = auto_result["best_match"]
                if best_match:
                    auto_jd_label = (
                        f"[Auto-ATS] Best-Fit Role: {best_match['title']}\n\n"
                        f"{best_match['description']}"
                    )
                    auto_matched = best_match["matched_skills"]
                    auto_missing = best_match["missing_skills"]
                else:
                    auto_jd_label = "[Auto-ATS] General Resume Readiness"
                    auto_matched = []
                    auto_missing = []

                existing_auto = get_existing_ats_analysis(
                    active_resume_id,
                    auto_jd_label,
                )
                auto_score = auto_result["overall_auto_ats_score"]
                if existing_auto and existing_auto["ats_score"] == auto_score:
                    auto_status = ("info", "Auto-ATS analysis is already saved in your account history.")
                else:
                    save_ats_analysis(
                        active_resume_id,
                        auto_jd_label,
                        auto_score,
                        auto_matched,
                        auto_missing,
                    )
                    auto_status = ("success", "Auto-ATS analysis saved to your account history.")

                auto_result["status_msg"] = auto_status
                st.session_state.auto_results_by_resume[active_resume_id] = auto_result

        auto_result = st.session_state.auto_results_by_resume.get(active_resume_id)
        if auto_result:
            if auto_result.get("status_msg"):
                kind, msg = auto_result["status_msg"]
                getattr(st, kind)(msg)
            best_match = auto_result["best_match"]
            a1, a2, a3, a4 = st.columns(4)
            a1.metric("Auto-ATS Overall", f"{auto_result['overall_auto_ats_score']}%")
            a2.metric("Resume Readiness", f"{auto_result['readiness_score']}/100")
            a3.metric("Best-Fit Role", best_match["title"] if best_match else "N/A")
            a4.metric(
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
                    r1, r2, r3 = st.columns(3)
                    r1.metric("Skill ATS Score", f"{role['ats_score']}%")
                    r2.metric("TF-IDF Similarity", f"{role['semantic_similarity']}%")
                    r3.metric("Hybrid Score", f"{role['hybrid_score']}%")

                    c_match, c_miss = st.columns(2)
                    with c_match:
                        st.markdown("**Matched Skills**")
                        render_skill_chips(role["matched_skills"], variant="matched")
                    with c_miss:
                        st.markdown("**Missing Skills**")
                        render_skill_chips(role["missing_skills"], variant="missing")

            st.info("Open **Resume Coach** in the top navbar for edits tailored to your best-fit role.")
    else:
        job_description = st.text_area(
            "Paste Job Description",
            height=200,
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
                    resume_text,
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
                    status_msg = ("success", "New ATS analysis saved to your account history.")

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
                    resume_text=resume_text,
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


def _render_coach_page(active_resume, resume_text, candidate_profile, use_ai, gemini_key):
    """Render the Resume Coach / Improvements page."""
    active_resume_id = active_resume["resume_id"]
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
            resume_text=resume_text,
            candidate_profile=candidate_profile,
        )
        plan_context = "General ATS readiness audit (run ATS Analyzer for role-specific edits)"
        plan_jd = None
        plan_matched = candidate_profile["skills"]
        plan_missing = []

    audit = plan["audit"]
    render_hero(
        "Resume Coach & Improvement Plan",
        plan_context,
        badge_text=f"Readiness Score: {audit['readiness_score']}/100  •  {active_resume['original_filename']}",
    )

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

    st.divider()
    st.markdown("#### Gemini AI Rewrite Coach")
    if st.button("Generate AI Rewrite Suggestions", type="primary", key=f"btn_ai_rewrite_{active_resume_id}"):
        with st.spinner("Generating tailored resume rewrites with Gemini..."):
            st.session_state.ai_rewrite_by_resume[active_resume_id] = (
                generate_ai_resume_suggestions(
                    resume_text=resume_text,
                    job_description=plan_jd,
                    matched_skills=plan_matched,
                    missing_skills=plan_missing,
                    audit_result=audit,
                    api_key=gemini_key,
                )
            )

    ai_result = st.session_state.ai_rewrite_by_resume.get(active_resume_id)
    if ai_result:
        if ai_result["source"] == "gemini":
            with st.container(border=True):
                st.markdown(ai_result["ai_text"])
        else:
            st.warning(ai_result["error"])


def _render_history_page(active_resume, resume_text, cleaned_text, candidate_profile):
    """Render parsed resume profile and saved ATS history."""
    active_resume_id = active_resume["resume_id"]
    analysis_history = get_ats_analyses_by_resume_id(active_resume_id)

    profile_tab, history_tab = st.tabs(["👤 Parsed Profile", f"📜 ATS History ({len(analysis_history)})"])

    with profile_tab:
        p1, p2, p3 = st.columns(3)
        with p1:
            with st.container(border=True):
                st.markdown("**Name**")
                st.write(candidate_profile["name"] or "Not found")
        with p2:
            with st.container(border=True):
                st.markdown("**Email**")
                st.write(candidate_profile["email"] or "Not found")
        with p3:
            with st.container(border=True):
                st.markdown("**Phone**")
                st.write(candidate_profile["phone"] or "Not found")

        edu_col, exp_col = st.columns(2)
        with edu_col:
            with st.container(border=True):
                st.markdown("**Education**")
                render_skill_chips(
                    [deg.upper() for deg in candidate_profile["education"]],
                    variant="neutral",
                    empty_message="No education details detected.",
                )
        with exp_col:
            with st.container(border=True):
                st.markdown("**Experience Signals**")
                render_skill_chips(
                    candidate_profile["experience"],
                    variant="neutral",
                    empty_message="No explicit experience duration detected.",
                )

        with st.container(border=True):
            st.markdown("**Skills by Category**")
            if candidate_profile["skill_categories"]:
                for category, skills_in_cat in candidate_profile["skill_categories"].items():
                    st.markdown(f"**{category.title()}**")
                    render_skill_chips(skills_in_cat, variant="neutral")
            else:
                st.caption("No skills detected.")

        with st.expander("View Raw & Cleaned Resume Text", expanded=False):
            raw_tab, clean_tab = st.tabs(["Extracted Text", "Cleaned Text"])
            with raw_tab:
                st.text_area("Extracted Content", resume_text, height=260, label_visibility="collapsed")
            with clean_tab:
                st.text_area("Cleaned Content", cleaned_text, height=260, label_visibility="collapsed")

    with history_tab:
        if analysis_history:
            for analysis in analysis_history:
                with st.container(border=True):
                    h1, h2 = st.columns([1, 3])
                    with h1:
                        st.metric(f"Run #{analysis['analysis_id']}", f"{analysis['ats_score']}%")
                        jd_text = analysis["job_description"] or ""
                        if jd_text.startswith("[Auto-ATS]"):
                            first_line = jd_text.splitlines()[0].replace("[Auto-ATS] ", "", 1).strip()
                            st.caption(f"Mode: Auto-ATS · {first_line}")
                        else:
                            st.caption("Mode: With Job Description")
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
            st.info("No ATS analyses saved for this resume yet. Run a check in **ATS Analyzer**.")


# --- Top Website Navigation Bar ---
current_user = get_current_user()
gemini_api_key = get_gemini_api_key()
use_ai = True

active_nav = st.session_state.get("nav_page", "home")
render_navbar(
    active_page=active_nav,
    user=current_user,
    on_navigate=_navigate,
    on_logout=lambda: (clear_user_session(redirect_page="home"), st.rerun()),
)

def _render_ats_preview():
    """Show the real ATS Analyzer UI for logged-out visitors; pop up login on action."""
    with st.container(key="resume_toolbar"):
        cols = st.columns([1.2, 4.4, 1.6], vertical_alignment="center")
        with cols[0]:
            st.markdown("**Active Resume**")
        with cols[1]:
            st.caption("Upload your PDF resume to analyze it (sign in when you click Analyze).")
        with cols[2]:
            if st.button("Upload PDF", use_container_width=True, key="preview_upload_btn"):
                _prompt_login("Please log in or create an account to upload your resume.", "ats")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Readiness Score", "—/100")
    k2.metric("Detected Skills", "—")
    k3.metric("Education Signals", "—")
    k4.metric("Saved ATS Runs", "—")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    ats_mode = st.radio(
        "Evaluation Mode",
        options=[
            "With Job Description",
            "Auto-ATS (Without Job Description)",
        ],
        horizontal=True,
        key="preview_ats_mode",
    )

    if ats_mode == "Auto-ATS (Without Job Description)":
        st.caption(
            "Automatically evaluates your resume readiness and matches your summary "
            "and skills against benchmark job roles."
        )
        if st.button("Run Auto-ATS Evaluation", type="primary", key="preview_auto_ats_btn"):
            _prompt_login("Please log in or create an account to run Auto-ATS evaluation.", "ats")
    else:
        st.text_area(
            "Paste Job Description",
            height=200,
            placeholder=(
                "Example: We are looking for a Data Scientist with Python, SQL, "
                "Pandas, Scikit-learn, and Machine Learning experience..."
            ),
            key="preview_jd_input",
        )
        if st.button(
            "Analyze Resume Against Job Description",
            type="primary",
            key="preview_analyze_btn",
        ):
            _prompt_login("Please log in or create an account to analyze your resume.", "ats")


def _render_coach_preview():
    """Show the real Resume Coach UI for logged-out visitors; pop up login on action."""
    render_hero(
        "Resume Coach & Improvement Plan",
        "Audit resume structure, quantify impact, fix weak phrasing, and get AI-assisted bullet rewrites.",
        badge_text="Readiness Audit • Prioritized Edits • Gemini AI Coach",
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Readiness Score", "—/100")
    c2.metric("Word Count", "—")
    c3.metric("Quantified Metrics", "—")
    c4.metric("Action Verbs", "—")

    sec1, sec2 = st.columns(2)
    with sec1:
        with st.container(border=True):
            st.markdown("**Checks Standard Sections**")
            render_skill_chips(["Summary", "Skills", "Experience", "Projects", "Education"], variant="matched")
    with sec2:
        with st.container(border=True):
            st.markdown("**Flags Common Weak Spots**")
            render_skill_chips(["Missing Metrics", "Weak Verbs", "Skill Gaps"], variant="missing")

    st.markdown("#### Prioritized Changes to Make")
    if st.button("Analyze & Generate Improvement Plan", type="primary", key="preview_coach_btn"):
        _prompt_login("Please log in or create an account to audit and improve your resume.", "coach")

    st.divider()
    st.markdown("#### Gemini AI Rewrite Coach")
    if st.button("Generate AI Rewrite Suggestions", type="secondary", key="preview_ai_rewrite_btn"):
        _prompt_login("Please log in or create an account to generate AI rewrite suggestions.", "coach")


def _render_history_preview():
    """Show a clean Profile & History preview for logged-out visitors."""
    profile_tab, history_tab = st.tabs(["👤 Parsed Profile", "📜 ATS History"])
    with profile_tab:
        with st.container(border=True):
            st.markdown("**Your Saved Resume Profile**")
            st.write("View extracted contact details, categorized skills, education, experience, and raw parsed text after signing in.")
            if st.button("Log In to View Profile", type="primary", key="preview_profile_login_btn"):
                _prompt_login("Please log in to view your saved resume profile.", "history")
    with history_tab:
        with st.container(border=True):
            st.markdown("**Saved ATS Analysis History**")
            st.write("Track every ATS run, matched skills, and missing skills over time in your private account.")
            if st.button("Log In to View History", type="primary", key="preview_history_login_btn"):
                _prompt_login("Please log in to view your ATS analysis history.", "history")


# --- Route Page ---
if active_nav == "home":
    _render_home(current_user)
elif active_nav in ("login", "signup"):
    if current_user:
        _navigate("ats")
    else:
        render_auth_page(default_tab=active_nav)
elif not current_user:
    if active_nav == "ats":
        _render_ats_preview()
    elif active_nav == "coach":
        _render_coach_preview()
    elif active_nav == "interview":
        render_interview_prep_preview(
            on_require_login=lambda msg: _prompt_login(msg, "interview")
        )
    elif active_nav == "history":
        _render_history_preview()
    else:
        _render_home(None)
else:
    user_id = current_user["user_id"]
    stored_resumes, active_resume, resume_text, cleaned_text, candidate_profile = _load_active_context(user_id)
    _render_resume_toolbar(stored_resumes, user_id)

    if not active_resume:
        _render_upload_prompt()
    elif not resume_text or not resume_text.strip():
        st.error("No readable text found in this PDF. It may be scanned or missing from disk.")
    elif active_nav == "ats":
        _render_ats_page(active_resume, resume_text, candidate_profile)
    elif active_nav == "coach":
        _render_coach_page(active_resume, resume_text, candidate_profile, use_ai, gemini_api_key)
    elif active_nav == "interview":
        render_interview_prep_view(
            resume_id=active_resume["resume_id"],
            resume_filename=active_resume["original_filename"],
            resume_text=resume_text,
            candidate_profile=candidate_profile,
            use_ai_prep=use_ai,
            gemini_api_key=gemini_api_key,
        )
    elif active_nav == "history":
        _render_history_page(active_resume, resume_text, cleaned_text, candidate_profile)

render_footer()
