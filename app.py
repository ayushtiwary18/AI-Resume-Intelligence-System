import streamlit as st
import os
import uuid

from database.operations import (
    save_resume,
    get_resume_by_hash,
    save_extracted_data,
    get_extracted_data_by_resume_id,
    save_ats_analysis,
    get_existing_ats_analysis,
    get_ats_analyses_by_resume_id,
    get_all_resumes,
    delete_resume
)
from resume_parser.extractor import extract_text
from preprocessing.cleaner import clean_text
from resume_parser.info_extractor import (
    extract_email,
    extract_phone,
    extract_name
)
from resume_parser.skill_extractor import extract_skills
from resume_parser.education_extractor import extract_education
from resume_parser.experience_extractor import extract_experience
from ats.jd_analyzer import extract_jd_skills
from ats.auto_matcher import evaluate_resume_without_jd
from ats.skill_gap_analyzer import analyze_skill_gap
from ats.jd_skill_importance import analyze_skill_importance
from ats.semantic_matcher import calculate_semantic_similarity
from ats.scorer import calculate_ats_score
from ats.recommendations import generate_recommendations
from ats.resume_improver import (
    audit_resume_structure,
    generate_improvement_plan,
    generate_ai_resume_suggestions,
)
from ats.relevant_resume_text import build_relevant_resume_text
from resume_parser.file_hash import calculate_file_hash
from ats.hybrid_matcher import calculate_hybrid_match_score
from ats.skill_normalizer import normalize_skills
from ats.skill_taxonomy import categorize_skills
from feature_engineering.profile_builder import build_candidate_profile
from ml_models.semantic_model import calculate_ml_similarity
from database.schema import create_tables

st.set_page_config(
    page_title="AI Resume Intelligence System",
    layout="wide"
)
create_tables()
st.title("AI Resume Intelligence System")

with st.sidebar:
    st.subheader("AI Coaching Settings")
    use_ai_suggestions = st.checkbox(
        "Enable AI Rewrite Suggestions (Gemini)",
        value=False,
        help="Uses Gemini when a key is configured; otherwise falls back to local deterministic suggestions."
    )
    gemini_api_key = st.text_input(
        "Gemini API Key (optional)",
        value=os.getenv("GEMINI_API_KEY", ""),
        type="password",
        help="Leave blank to use local deterministic resume improvement suggestions."
    )

if "active_resume_id" not in st.session_state:
    st.session_state.active_resume_id = None

uploaded_file = st.file_uploader(
    "Upload Resume",
    type=["pdf"]
)

if uploaded_file:

    upload_folder = "uploads/resumes"
    os.makedirs(upload_folder, exist_ok=True)

    # Get uploaded file bytes
    file_bytes = uploaded_file.getvalue()

    # Calculate hash
    file_hash = calculate_file_hash(file_bytes)

    # Check for duplicate resume
    existing_resume = get_resume_by_hash(file_hash)

    is_new_resume = existing_resume is None

    if existing_resume:

        st.info("This resume already exists in the system.")

        resume_id = existing_resume["resume_id"]
        file_path = existing_resume["file_path"]

    else:

        # Create unique filename
        unique_filename = f"{uuid.uuid4()}.pdf"

        file_path = os.path.join(
            upload_folder,
            unique_filename
        )

        # Save PDF temporarily
        with open(file_path, "wb") as f:
            f.write(file_bytes)

    # Extract resume text before database insertion
    try:
        resume_text = extract_text(file_path)

    except Exception as error:

        st.error(
            f"Unable to process this PDF: {error}"
        )

        # Remove temporary file if this is a new upload
        if is_new_resume and os.path.exists(file_path):
            os.remove(file_path)

        st.stop()

    # Validate extracted text
    if not resume_text or not resume_text.strip():

        st.error(
            "No readable text found in this PDF. "
            "Please upload a text-based resume."
        )

        # Remove temporary file if this is a new upload
        if is_new_resume and os.path.exists(file_path):
            os.remove(file_path)

    else:

        # Save metadata only after successful validation
        if is_new_resume:

            resume_id = save_resume(
                uploaded_file.name,
                unique_filename,
                file_path,
                file_hash
            )

            st.success(
                "New resume uploaded and saved successfully!"
            )

        # Make valid resume active
        st.session_state.active_resume_id = resume_id

        cleaned_text = clean_text(resume_text)

        email = extract_email(resume_text)
        phone = extract_phone(resume_text)
        name = extract_name(resume_text)

        skills = extract_skills(cleaned_text)
        education = extract_education(cleaned_text)
        experience = extract_experience(cleaned_text)

        # Check whether extracted data already exists
        existing_extracted_data = (
            get_extracted_data_by_resume_id(resume_id)
        )

        if not existing_extracted_data:

            save_extracted_data(
                resume_id,
                name,
                email,
                phone,
                skills,
                education,
                experience
            )

            st.success(
                "Extracted data saved to database."
            )

        else:

            st.info(
                "Extracted data already exists."
            )

st.subheader("Select Resume")

stored_resumes = get_all_resumes()


if stored_resumes:

    resume_options = {
        f"{resume['original_filename']} | "
        f"Uploaded: {resume['upload_time']}": resume
        for resume in stored_resumes
    }

    selected_resume_label = st.selectbox(
        "Choose a resume",
        list(resume_options.keys())
    )

    selected_resume = resume_options[
        selected_resume_label
    ]

    selected_resume_id = selected_resume[
        "resume_id"
    ]

    selected_file_path = selected_resume[
        "file_path"
    ]

    st.write(
        "Resume ID:",
        selected_resume_id
    )

    st.write(
        "File:",
        selected_resume["original_filename"]
    )

    if st.button("Use Selected Resume"):

        if os.path.exists(selected_file_path):

            st.session_state.active_resume_id = (
                selected_resume_id
            )

            st.success(
                "Selected resume is now active."
            )

            st.rerun()
        else:

            st.error(
                "Resume file not found."
            )

    if st.button("Delete Selected Resume"):

        result = delete_resume(
            selected_resume_id
        )

        if result:

            # Clear active resume if it was deleted
            if (
                st.session_state.active_resume_id
                == selected_resume_id
            ):
                st.session_state.active_resume_id = None

            st.success(
                "Resume deleted successfully."
            )

            st.rerun()
        else:

            st.error(
                "Resume could not be deleted."
            )
else:

    st.info(
        "No resumes stored yet."
    )

active_resume_id = (
    st.session_state.active_resume_id
)

if active_resume_id is not None:

    # Get active resume information
    active_resume = None

    for resume in stored_resumes:

        if resume["resume_id"] == active_resume_id:

            active_resume = resume
            break

    if active_resume:

        active_file_path = active_resume[
            "file_path"
        ]

        active_resume_text = extract_text(
            active_file_path
        )

        active_cleaned_text = clean_text(
            active_resume_text
        )

        active_email = extract_email(active_resume_text)
        active_phone = extract_phone(active_resume_text)
        active_name = extract_name(active_resume_text)

        extracted_data = get_extracted_data_by_resume_id(
            active_resume_id
        )

        if extracted_data:
            active_skills = (
                extracted_data["skills"].split(", ")
                if extracted_data["skills"] else []
            )

            active_education = (
                extracted_data["education"].split(", ")
                if extracted_data["education"] else []
            )

            active_experience = (
                extracted_data["experience"].split(", ")
                if extracted_data["experience"] else []
            )

            active_name = extracted_data["name"] or active_name
            active_email = extracted_data["email"] or active_email
            active_phone = extracted_data["phone"] or active_phone

        else:
            active_skills = extract_skills(active_cleaned_text)
            active_education = extract_education(active_cleaned_text)
            active_experience = extract_experience(active_cleaned_text)

        candidate_profile = build_candidate_profile(
            name=active_name,
            email=active_email,
            phone=active_phone,
            skills=active_skills,
            education=active_education,
            experience=active_experience
        )

        active_name = candidate_profile["name"]
        active_email = candidate_profile["email"]
        active_phone = candidate_profile["phone"]
        active_skills = candidate_profile["skills"]
        active_education = candidate_profile["education"]
        active_experience = candidate_profile["experience"]
        resume_skill_categories = candidate_profile["skill_categories"]

        st.subheader("Resume Summary")

        extracted_data = (
            get_extracted_data_by_resume_id(
                active_resume_id
            )
        )
    
        skill_count = 0
        education_count = 0

        st.subheader("ATS Score History")

        analysis_history = get_ats_analyses_by_resume_id(
            active_resume_id
        )

        if analysis_history:

            for analysis in analysis_history:

                with st.container(border=True):

                    st.write(
                        f"### Analysis {analysis['analysis_id']}"
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        st.metric(
                            "ATS Score",
                            f"{analysis['ats_score']}%"
                        )

                    with col2:
                        st.write("**Analyzed On:**")
                        st.write(
                            analysis["analysis_time"]
                        )

                    st.write("**Matched Skills:**")

                    if analysis["matched_skills"]:
                        st.write(
                            analysis["matched_skills"]
                        )
                    else:
                        st.write("None")

                    st.write("**Missing Skills:**")

                    if analysis["missing_skills"]:
                        st.write(
                            analysis["missing_skills"]
                        )
                    else:
                        st.write("None")
        else:

            st.info(
                "No ATS analyses found for this resume."
            )


        if extracted_data:

            if extracted_data["skills"]:

                skill_count = len(
                    extracted_data["skills"].split(", ")
                )

            if extracted_data["education"]:

                education_count = len(
                    extracted_data["education"].split(", ")
                )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Resume ID",
            active_resume_id
        )

        col2.metric(
            "Skills",
            skill_count
        )

        col3.metric(
            "Education",
            education_count
        )

        col4.metric(
            "ATS Analyses",
            len(analysis_history)
        )

        if active_resume_text.strip():

            st.subheader(
                "Extracted Resume Text"
            )

            st.text_area(
                "Resume Content",
                active_resume_text,
                height=350
            )

            st.subheader(
                "Cleaned Resume Text"
            )

            st.text_area(
                "Cleaned Content",
                active_cleaned_text,
                height=350
            )

            st.subheader(
                "Extracted Information"
            )

            st.write(
                "Name:",
                active_name
                if active_name
                else "Not Found"
            )

            st.write(
                "Email:",
                active_email
                if active_email
                else "Not Found"
            )

            st.write(
                "Phone:",
                active_phone
                if active_phone
                else "Not Found"
            )

            st.subheader(
                "Extracted Skills"
            )

            if active_skills:

                for skill in active_skills:

                    st.write(
                        "•",
                        skill.title()
                    )
            else:
                st.warning(
                    "No skills found."
                )

            st.subheader(
                "Education"
            )

            if active_education:

                for degree in active_education:

                    st.write(
                        "•",
                        degree.upper()
                    )
            else:

                st.warning(
                    "No education details found."
                )

            st.subheader(
                "Experience"
            )

            if active_experience:

                for item in active_experience:

                    st.write(
                        "•",
                        item
                    )
            else:

                st.warning(
                    "No experience duration found."
                )

            st.subheader("Resume Readiness Audit")

            general_audit = audit_resume_structure(
                active_resume_text,
                candidate_profile
            )

            audit_col1, audit_col2, audit_col3, audit_col4 = st.columns(4)
            audit_col1.metric(
                "Readiness Score",
                f"{general_audit['readiness_score']}/100"
            )
            audit_col2.metric(
                "Word Count",
                general_audit["word_count"]
            )
            audit_col3.metric(
                "Quantified Metrics",
                general_audit["metrics_count"]
            )
            audit_col4.metric(
                "Action Verbs",
                general_audit["action_verbs_count"]
            )

            with st.expander("View General Resume Change Suggestions", expanded=False):
                if general_audit["missing_sections"]:
                    st.write(
                        "**Missing Standard Sections:**",
                        ", ".join(general_audit["missing_sections"])
                    )
                for item in general_audit["suggestions"]:
                    st.write(
                        f"**[{item['priority']}] {item['category']}:** "
                        f"{item['issue']} — *{item['action']}*"
                    )
                    if item.get("example"):
                        st.caption(f"Example: {item['example']}")

            st.subheader(
                "ATS Evaluation Mode"
            )

            ats_mode = st.radio(
                "Choose how you want to check your ATS score:",
                options=[
                    "With Job Description",
                    "Auto-ATS (Without Job Description)",
                ],
                horizontal=True,
            )

            if ats_mode == "Auto-ATS (Without Job Description)":

                st.caption(
                    "Evaluates your resume readiness and automatically matches your "
                    "summary and skills against related benchmark roles and active jobs."
                )

                if st.button("Run Auto-ATS Evaluation"):

                    auto_result = evaluate_resume_without_jd(
                        resume_text=active_resume_text,
                        candidate_profile=candidate_profile,
                    )

                    best_match = auto_result["best_match"]

                    mcol1, mcol2, mcol3, mcol4 = st.columns(4)
                    mcol1.metric(
                        "Auto-ATS Overall Score",
                        f"{auto_result['overall_auto_ats_score']}%"
                    )
                    mcol2.metric(
                        "Resume Readiness",
                        f"{auto_result['readiness_score']}/100"
                    )
                    mcol3.metric(
                        "Best-Fit Role",
                        best_match["title"] if best_match else "N/A"
                    )
                    mcol4.metric(
                        "Best-Fit Hybrid Match",
                        f"{best_match['hybrid_score']}%" if best_match else "0%"
                    )

                    if auto_result["resume_summary_excerpt"]:
                        st.markdown("**Detected Resume Summary / Opening Focus**")
                        st.write(auto_result["resume_summary_excerpt"])

                    st.subheader("Top Matching Roles & Related Jobs")

                    for rank, role in enumerate(auto_result["top_matches"], start=1):
                        with st.expander(
                            f"#{rank} {role['title']} ({role['source']}) — "
                            f"Hybrid Match: {role['hybrid_score']}%",
                            expanded=(rank == 1),
                        ):
                            rcol1, rcol2, rcol3 = st.columns(3)
                            rcol1.metric("Skill ATS Score", f"{role['ats_score']}%")
                            rcol2.metric("TF-IDF Similarity", f"{role['semantic_similarity']}%")
                            rcol3.metric("Hybrid Score", f"{role['hybrid_score']}%")

                            st.write(
                                "**Matched Skills:**",
                                ", ".join(s.title() for s in role["matched_skills"]) or "None"
                            )
                            st.write(
                                "**Missing Skills:**",
                                ", ".join(s.title() for s in role["missing_skills"]) or "None"
                            )

                    st.subheader("Suggested Resume Changes (For Best-Fit Role)")
                    plan = auto_result["improvement_plan"]
                    for item in plan["suggestions"]:
                        with st.container(border=True):
                            st.write(f"**[{item['priority']}] {item['category']}**")
                            st.write(item["issue"])
                            st.write(f"**What to change:** {item['action']}")
                            if item.get("example"):
                                st.caption(f"Example: {item['example']}")

                    st.markdown("**Suggested Resume Summary Draft**")
                    st.info(plan["suggested_summary"])

                    if use_ai_suggestions and best_match:
                        st.subheader("AI-Assisted Rewrite Suggestions")
                        ai_result = generate_ai_resume_suggestions(
                            resume_text=active_resume_text,
                            job_description=best_match["description"],
                            matched_skills=best_match["matched_skills"],
                            missing_skills=best_match["missing_skills"],
                            audit_result=plan["audit"],
                            api_key=gemini_api_key,
                        )
                        if ai_result["source"] == "gemini":
                            st.markdown(ai_result["ai_text"])
                        else:
                            st.warning(ai_result["error"])

                    st.info(
                        "Tip: Open **Interview Prep** in the left sidebar to practice "
                        "interview questions tailored to this resume and role."
                    )

            else:

                st.subheader(
                    "Job Description"
                )

                job_description = st.text_area(
                    "Paste the job description here",
                    height=250,
                    placeholder=(
                        "Example: We are looking for a "
                        "Data Scientist with Python, SQL, "
                        "Pandas and Machine Learning skills..."
                    )
                )

                if job_description.strip():

                    if st.button(
                        "Analyze Resume Against Job Description"
                    ):

                        existing_analysis = (
                            get_existing_ats_analysis(
                                active_resume_id,
                                job_description
                            )
                        )

                        required_skills = extract_jd_skills(job_description)
                        required_skills = normalize_skills(required_skills)
                        jd_skill_categories = categorize_skills(required_skills)
                        skill_importance = (
                            analyze_skill_importance(
                                job_description,
                                required_skills
                            )
                            if required_skills
                            else {}
                        )

                        if existing_analysis:

                            st.info(
                                "This resume has already been "
                                "analyzed against this Job Description."
                            )

                            relevant_resume_text = build_relevant_resume_text(
                                active_resume_text,
                                active_skills,
                                active_education,
                                active_experience
                            )

                            semantic_similarity = calculate_semantic_similarity(
                                relevant_resume_text,
                                job_description
                            )

                            score = existing_analysis["ats_score"]
                            hybrid_score = calculate_hybrid_match_score(
                                score,
                                semantic_similarity
                            )

                            score = existing_analysis[
                                "ats_score"
                            ]

                            matched_skills = (
                                existing_analysis[
                                    "matched_skills"
                                ].split(", ")
                                if existing_analysis[
                                    "matched_skills"
                                ]
                                else []
                            )

                            missing_skills = (
                                existing_analysis[
                                    "missing_skills"
                                ].split(", ")
                                if existing_analysis[
                                    "missing_skills"
                                ]
                                else []
                            )
                        else:
                        

                            st.subheader("Detected Job Description Skills")

                            if required_skills:

                                for skill in required_skills:

                                    skill_data = skill_importance.get(
                                        skill.lower(),
                                        {}
                                    )

                                    count = skill_data.get("count", 0)
                                    importance = skill_data.get(
                                        "importance",
                                        "Normal"
                                    )

                                    st.write(
                                        f"• **{skill.title()}** — "
                                        f"{importance} Importance "
                                        f"({count} occurrence(s))"
                                    )

                            else:

                                st.warning(
                                    "No recognized skills were found "
                                    "in the job description."
                                )
                            
                            skill_gap = analyze_skill_gap(
                                active_skills,
                                required_skills
                            )

                            st.subheader("Skill Gap Analysis")

                            st.write(
                                f"Your resume matches "
                                f"{len(skill_gap['matched_skills'])} out of "
                                f"{len(required_skills)} required skills."
                            )

                            col1, col2 = st.columns(2)

                            with col1:
                                st.metric(
                                    "Skill Match",
                                    f"{skill_gap['match_percentage']}%"
                                )

                            with col2:
                                st.metric(
                                    "Skill Gap",
                                    f"{skill_gap['gap_percentage']}%"
                                )

                            (
                                score,
                                matched_skills,
                                missing_skills
                            ) = calculate_ats_score(
                                active_skills,
                                required_skills
                            )

                            relevant_resume_text = build_relevant_resume_text(
                                active_resume_text,
                                active_skills,
                                active_education,
                                active_experience
                            )

                            semantic_similarity = calculate_semantic_similarity(
                                relevant_resume_text,
                                job_description
                            )

                            hybrid_score = calculate_hybrid_match_score(
                                score,
                                semantic_similarity
                            )

                            save_ats_analysis(
                                active_resume_id,
                                job_description,
                                score,
                                matched_skills,
                                missing_skills
                            )

                            st.success(
                                "New ATS analysis saved to database."
                            )

                        ml_semantic_similarity = calculate_ml_similarity(
                            relevant_resume_text,
                            job_description
                        )

                        st.subheader("Resume Skill Categories")

                        if resume_skill_categories:
                            for category, skills in resume_skill_categories.items():
                                st.write(
                                    f"**{category.title()}**: "
                                    f"{', '.join(skill.title() for skill in skills)}"
                                )
                        else:
                            st.info("No skill categories identified in the resume.")

                        st.subheader("Job Description Skill Categories")

                        if jd_skill_categories:
                            for category, skills in jd_skill_categories.items():
                                st.write(
                                    f"**{category.title()}**: "
                                    f"{', '.join(skill.title() for skill in skills)}"
                                )
                        else:
                            st.info("No skill categories identified in the job description.")

                        st.subheader(
                            "ATS Analysis"
                        )
                        st.subheader("Resume-JD Match")

                        col1, col2 = st.columns(2)

                        with col1:
                            st.metric(
                                "Semantic Similarity",
                                f"{semantic_similarity}%"
                            )

                        with col2:
                            st.metric(
                                "Hybrid Match Score",
                                f"{hybrid_score}%"
                            )
                        
                        st.subheader("Resume-JD Semantic Similarity")

                        col1, col2 = st.columns(2)

                        with col1:
                            st.metric(
                                "TF-IDF Similarity",
                                f"{semantic_similarity}%"
                            )

                        with col2:
                            st.metric(
                                "MiniLM Contextual Similarity",
                                f"{ml_semantic_similarity}%"
                            )

                        st.caption(
                            "MiniLM is experimental. Its similarity score "
                            "is not a candidate suitability probability and "
                            "does not affect the ATS or Hybrid Match Score."
                        )

                        total_required_skills = (
                            len(matched_skills) + len(missing_skills)
                        )

                        col1, col2, col3, col4 = st.columns(4)

                        col1.metric(
                            "ATS Match Score",
                            f"{score}%"
                        )

                        col2.metric(
                            "Required Skills",
                            total_required_skills
                        )

                        col3.metric(
                            "Matched Skills",
                            len(matched_skills)
                        )

                        col4.metric(
                            "Missing Skills",
                            len(missing_skills)
                        )

                        st.progress(
                            int(score) / 100,
                            text=f"ATS Match Score: {score}%"
                        )

                        st.subheader("Skill Match Breakdown")

                        if total_required_skills > 0:

                            match_percentage = (
                                len(matched_skills)
                                / total_required_skills
                            ) * 100

                            st.write(
                                f"Your resume matches "
                                f"{len(matched_skills)} out of "
                                f"{total_required_skills} required skills."
                            )

                            st.progress(
                                int(match_percentage) / 100,
                                text=f"Skill Match: {match_percentage:.1f}%"
                            )

                        else:

                            st.info(
                                "No required skills were identified "
                                "from the job description."
                            )

                        matched_col, missing_col = (
                            st.columns(2)
                        )

                        with matched_col:

                            st.subheader(
                                "Matched Skills"    
                            )

                            if matched_skills:

                                for skill in matched_skills:

                                    st.write(
                                        "✓",
                                        skill.title()
                                    )
                            else:
                                st.info(
                                    "No matching skills found."
                                )

                        with missing_col:
                            st.subheader(
                                "Missing Skills"
                            )

                            if missing_skills:

                                for skill in missing_skills:

                                    st.write(
                                        "✗",
                                        skill.title()
                                    )
                            else:

                                st.info(
                                    "No missing skills."
                                )

                        recommendations = (
                            generate_recommendations(
                                score,
                                matched_skills,
                                missing_skills
                            )
                        )

                        st.subheader(
                            "Recommendations"
                        )

                        for recommendation in recommendations:

                            st.write(
                                "•",
                                recommendation
                            )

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

                        st.subheader("Suggested Resume Changes")

                        for item in improvement_plan["suggestions"]:
                            with st.container(border=True):
                                st.write(
                                    f"**[{item['priority']}] {item['category']}**"
                                )
                                st.write(item["issue"])
                                st.write(f"**What to change:** {item['action']}")
                                if item.get("example"):
                                    st.caption(f"Example: {item['example']}")

                        st.markdown("**Suggested Resume Summary Draft**")
                        st.info(improvement_plan["suggested_summary"])

                        if use_ai_suggestions:
                            st.subheader("AI-Assisted Rewrite Suggestions")
                            ai_result = generate_ai_resume_suggestions(
                                resume_text=active_resume_text,
                                job_description=job_description,
                                matched_skills=matched_skills,
                                missing_skills=missing_skills,
                                audit_result=improvement_plan["audit"],
                                api_key=gemini_api_key,
                            )
                            if ai_result["source"] == "gemini":
                                st.markdown(ai_result["ai_text"])
                            else:
                                st.warning(ai_result["error"])
        else:
            st.error(
                "No readable text found. "
                "The PDF may be scanned."
            )