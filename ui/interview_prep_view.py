import streamlit as st

from ats.auto_matcher import evaluate_resume_without_jd
from interview_prep.question_generator import (
    evaluate_practice_answer,
    evaluate_practice_answer_with_ai,
    generate_ai_interview_prep,
    generate_interview_prep,
)
from ui.components import render_hero, render_skill_chips


def render_interview_prep_preview(on_require_login):
    """Render the real Interview Prep page layout before login; prompt login on action."""
    render_hero(
        "Interview Preparation Coach",
        "Practice targeted technical, skill-gap, resume deep-dive, and behavioral STAR questions.",
        badge_text="Resume-Grounded • JD-Tailored • Optional Gemini Coaching",
    )

    prep_source = st.radio(
        "Preparation Mode",
        options=[
            "Resume Only (Auto-detect best-fit role)",
            "Paste a Job Description",
        ],
        horizontal=True,
        key="preview_prep_mode",
    )

    if prep_source == "Paste a Job Description":
        st.text_area(
            "Target Job Description",
            height=160,
            placeholder="Paste the job description you are interviewing for...",
            key="preview_prep_jd",
        )

    skill_col1, skill_col2 = st.columns(2)
    with skill_col1:
        with st.container(border=True):
            st.markdown("**Focus Skills (Your Strengths)**")
            render_skill_chips(["Python", "SQL", "Machine Learning"], variant="matched")
    with skill_col2:
        with st.container(border=True):
            st.markdown("**Gap Skills (Concepts to Prepare)**")
            render_skill_chips(["Docker", "AWS"], variant="missing")

    if st.button(
        "Generate Interview Prep Questions",
        type="primary",
        key="preview_generate_prep_btn",
    ):
        on_require_login("Please log in or create an account to generate interview questions.")

    tab_tech, tab_gap, tab_deep, tab_behav, tab_ai = st.tabs(
        [
            "💻 Technical",
            "🧩 Skill Gaps",
            "📌 Resume Deep-Dive",
            "🗣️ Behavioral STAR",
            "✨ AI Mock Guide",
        ]
    )

    with tab_tech:
        with st.container(border=True):
            st.markdown("**Skill-Specific Technical Questions**")
            st.write("Get practical questions tailored directly to the tools and languages listed on your resume, complete with talking points and practice-answer scoring.")
            if st.button("Start Technical Practice", key="preview_start_tech_btn"):
                on_require_login("Please log in to practice technical interview questions.")

    with tab_gap:
        with st.container(border=True):
            st.markdown("**Skill-Gap Readiness Questions**")
            st.write("Prepare honest, structured bridging answers for job-description skills that are not yet highlighted on your resume.")
            if st.button("Start Skill-Gap Practice", key="preview_start_gap_btn"):
                on_require_login("Please log in to practice skill-gap questions.")

    with tab_deep:
        with st.container(border=True):
            st.markdown("**Resume & Project Deep-Dive**")
            st.write("Walk through questions drawn directly from your resume bullets, metrics, and academic/work experience.")
            if st.button("Generate Deep-Dive Questions", key="preview_start_deep_btn"):
                on_require_login("Please log in to generate resume deep-dive questions.")

    with tab_behav:
        with st.container(border=True):
            st.markdown("**Behavioral & Role-Fit (STAR)**")
            st.write("Practice debugging, stakeholder communication, and role-fit questions using STAR talking points.")
            if st.button("Start Behavioral Practice", key="preview_start_behav_btn"):
                on_require_login("Please log in to practice behavioral questions.")

    with tab_ai:
        with st.container(border=True):
            st.markdown("**Custom AI Mock Interview Guide (Gemini)**")
            st.write("Generate customized mock questions and answer feedback powered by Gemini.")
            if st.button("Generate Custom AI Mock Interview Guide", type="primary", key="preview_ai_prep_btn"):
                on_require_login("Please log in to generate an AI mock interview guide.")


def render_interview_prep_view(
    resume_id,
    resume_filename,
    resume_text,
    candidate_profile,
    use_ai_prep=True,
    gemini_api_key=None,
):
    """Render the Interview Preparation Coach view inside the main website layout."""
    if "ai_prep_by_resume" not in st.session_state:
        st.session_state.ai_prep_by_resume = {}

    candidate_label = candidate_profile.get("name") or resume_filename
    render_hero(
        "Interview Preparation Coach",
        "Practice targeted technical, skill-gap, resume deep-dive, and behavioral STAR questions.",
        badge_text=f"Candidate: {candidate_label}  •  Resume: {resume_filename}",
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
            height=160,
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

                    answer_key = f"practice_{resume_id}_{section_key}_{idx}"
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

                        if st.button(
                            "Get Gemini Feedback on This Answer",
                            key=f"ai_fb_{resume_id}_{section_key}_{idx}",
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
        if st.button("Generate Custom AI Mock Interview Guide", type="primary", key=f"btn_ai_prep_{resume_id}"):
            with st.spinner("Generating tailored mock interview questions with Gemini..."):
                st.session_state.ai_prep_by_resume[resume_id] = (
                    generate_ai_interview_prep(
                        resume_text=resume_text,
                        job_description=target_jd,
                        matched_skills=prep["focus_skills"],
                        missing_skills=prep["gap_skills"],
                        api_key=gemini_api_key,
                    )
                )

        ai_prep = st.session_state.ai_prep_by_resume.get(resume_id)
        if ai_prep:
            if ai_prep["source"] == "gemini":
                with st.container(border=True):
                    st.markdown(ai_prep["ai_text"])
            else:
                st.warning(ai_prep["error"])
