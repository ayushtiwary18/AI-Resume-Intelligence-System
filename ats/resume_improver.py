import os
import re


STANDARD_SECTIONS = {
    "summary": (
        "Summary / Objective",
        [r"\bsummary\b", r"\bprofessional summary\b", r"\bobjective\b", r"\bcareer objective\b", r"\bprofile\b"],
    ),
    "skills": (
        "Skills",
        [r"\bskills\b", r"\btechnical skills\b", r"\bcore competencies\b", r"\btechnologies\b"],
    ),
    "experience": (
        "Experience",
        [r"\bexperience\b", r"\bwork experience\b", r"\bemployment\b", r"\binternships?\b"],
    ),
    "projects": (
        "Projects",
        [r"\bprojects?\b", r"\bkey projects\b", r"\bacademic projects\b"],
    ),
    "education": (
        "Education",
        [r"\beducation\b", r"\bacademic background\b", r"\bqualifications?\b"],
    ),
}

WEAK_PHRASES = [
    "responsible for",
    "worked on",
    "helped with",
    "assisted in",
    "duties included",
    "tasked with",
    "handled",
]

STRONG_ACTION_VERBS = [
    "developed",
    "built",
    "designed",
    "engineered",
    "implemented",
    "analyzed",
    "automated",
    "optimized",
    "created",
    "led",
    "deployed",
    "improved",
    "reduced",
    "increased",
    "architected",
    "trained",
    "evaluated",
]

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def _detect_sections(resume_text):
    """Return present and missing standard ATS section labels."""
    text_lower = resume_text.lower()
    present = []
    missing = []

    for label, patterns in STANDARD_SECTIONS.values():
        if any(re.search(pattern, text_lower) for pattern in patterns):
            present.append(label)
        else:
            missing.append(label)

    return present, missing


def _count_quantified_metrics(resume_text):
    """Count impact metrics (percentages, currency, multipliers, scaled counts)."""
    metric_patterns = [
        r"\b\d+(?:\.\d+)?\s*%",
        r"[$₹€£]\s*\d+(?:,\d{3})*(?:\.\d+)?[kKmMbB]?",
        r"\b\d+(?:\.\d+)?x\b",
        (
            r"\b\d+(?:,\d{3})*\+?\s+"
            r"(?:users|customers|clients|records|rows|datasets|models|projects|"
            r"requests|transactions|hours|days|months|weeks|engineers|students)\b"
        ),
    ]

    matches = []
    for pattern in metric_patterns:
        matches.extend(re.findall(pattern, resume_text, flags=re.IGNORECASE))

    return len(matches)


def _find_weak_phrases(resume_text):
    """Find weak or passive phrases commonly flagged in resume reviews."""
    text_lower = resume_text.lower()
    found = []

    for phrase in WEAK_PHRASES:
        if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text_lower):
            found.append(phrase)

    return found


def _count_action_verbs(resume_text):
    """Count distinct strong action verbs present in the resume."""
    text_lower = resume_text.lower()
    return sum(
        1
        for verb in STRONG_ACTION_VERBS
        if re.search(r"\b" + re.escape(verb) + r"\b", text_lower)
    )


def _add_suggestion(suggestions, priority, category, issue, action, example=None):
    suggestions.append(
        {
            "priority": priority,
            "category": category,
            "issue": issue,
            "action": action,
            "example": example,
        }
    )


def audit_resume_structure(resume_text, candidate_profile=None):
    """
    Audit a resume for ATS readiness, structure, contact details,
    quantified impact, action verbs, and length.
    """
    candidate_profile = candidate_profile or {}
    text = (resume_text or "").strip()

    if not text:
        return {
            "readiness_score": 0,
            "word_count": 0,
            "present_sections": [],
            "missing_sections": [label for label, _ in STANDARD_SECTIONS.values()],
            "metrics_count": 0,
            "action_verbs_count": 0,
            "weak_phrases": [],
            "suggestions": [
                {
                    "priority": "High",
                    "category": "Content",
                    "issue": "No readable resume text was detected.",
                    "action": "Upload a text-based PDF resume rather than a scanned image.",
                    "example": None,
                }
            ],
        }

    word_count = len(text.split())
    present_sections, missing_sections = _detect_sections(text)
    metrics_count = _count_quantified_metrics(text)
    weak_phrases = _find_weak_phrases(text)
    action_verbs_count = _count_action_verbs(text)

    skills = candidate_profile.get("skills") or []
    education = candidate_profile.get("education") or []
    experience = candidate_profile.get("experience") or []

    suggestions = []
    score = 100

    # 1. Contact details
    if not candidate_profile.get("name"):
        score -= 5
        _add_suggestion(
            suggestions,
            "Medium",
            "Contact & Header",
            "Candidate name was not clearly detected at the top.",
            "Place your full name on the first line using plain text (avoid putting it inside images or graphics).",
        )

    if not candidate_profile.get("email"):
        score -= 10
        _add_suggestion(
            suggestions,
            "High",
            "Contact & Header",
            "Email address is missing or unreadable.",
            "Add a professional email address in plain text near the top of your resume.",
        )

    if not candidate_profile.get("phone"):
        score -= 5
        _add_suggestion(
            suggestions,
            "Medium",
            "Contact & Header",
            "Phone number is missing or unreadable.",
            "Include a reachable phone number with country/area code in the header.",
        )

    # 2. Section structure
    if "Summary / Objective" in missing_sections:
        score -= 10
        _add_suggestion(
            suggestions,
            "High",
            "Structure",
            "No Summary or Objective section detected.",
            "Add a 2–3 line Professional Summary at the top highlighting your core skills, experience level, and target role.",
            example="Data Science graduate skilled in Python, SQL, and Machine Learning, with hands-on experience building predictive models and interactive dashboards.",
        )

    if "Skills" in missing_sections:
        score -= 10
        _add_suggestion(
            suggestions,
            "High",
            "Structure",
            "No dedicated Skills section heading detected.",
            "Add a clear 'Technical Skills' section so ATS parsers can extract your stack reliably.",
        )

    if "Projects" in missing_sections and "Experience" in missing_sections:
        score -= 15
        _add_suggestion(
            suggestions,
            "High",
            "Structure",
            "Neither Experience nor Projects section heading was detected.",
            "Add an 'Experience' and/or 'Projects' section with bullet points showing what you built and the tools used.",
        )
    elif "Projects" in missing_sections:
        score -= 5
        _add_suggestion(
            suggestions,
            "Low",
            "Structure",
            "No dedicated Projects section detected.",
            "If you are a student or career switcher, add a 'Projects' section demonstrating applied skills.",
        )

    if "Education" in missing_sections or not education:
        score -= 5
        _add_suggestion(
            suggestions,
            "Medium",
            "Education",
            "Education details or section heading are unclear.",
            "Include a clear 'Education' section with standard degree names (e.g., B.Tech, B.Sc, MCA) and graduation year.",
        )

    # 3. Quantified impact
    if metrics_count == 0:
        score -= 15
        _add_suggestion(
            suggestions,
            "High",
            "Impact & Metrics",
            "No quantified achievements (percentages, counts, scale, or time saved) were found.",
            "Quantify outcomes in your experience/project bullets using numbers, percentages, dataset sizes, or performance gains.",
            example="Before: 'Built a machine learning model for churn prediction.' -> After: 'Built a churn prediction model in Scikit-learn on 50,000+ records, improving recall by 14%.'",
        )
    elif metrics_count < 2:
        score -= 7
        _add_suggestion(
            suggestions,
            "Medium",
            "Impact & Metrics",
            "Very few quantified metrics detected.",
            "Aim for at least 2–4 measurable results across your projects or work experience.",
        )

    # 4. Action verbs & weak phrasing
    if weak_phrases:
        score -= min(10, 3 * len(weak_phrases))
        _add_suggestion(
            suggestions,
            "Medium",
            "Wording & Clarity",
            f"Weak or passive phrases found: {', '.join(weak_phrases)}.",
            "Replace passive phrasing with strong action verbs (e.g., Developed, Engineered, Automated, Optimized, Analyzed).",
            example="Before: 'Responsible for cleaning data using Python.' -> After: 'Automated data cleaning pipelines in Python and Pandas, cutting prep time by 40%.'",
        )

    if action_verbs_count < 3:
        score -= 8
        _add_suggestion(
            suggestions,
            "Medium",
            "Wording & Clarity",
            "Few strong action verbs detected in bullet descriptions.",
            "Start each bullet point with a strong action verb describing what you built, analyzed, or improved.",
        )

    # 5. Skills & experience signals
    if len(skills) < 5:
        score -= 10
        _add_suggestion(
            suggestions,
            "High",
            "Skills Visibility",
            f"Only {len(skills)} recognized technical skill(s) extracted.",
            "List your programming languages, libraries, databases, and tools explicitly using standard industry names.",
        )

    if not experience:
        _add_suggestion(
            suggestions,
            "Low",
            "Experience Clarity",
            "Total years of experience was not explicitly detected.",
            "If applicable, state your total experience in your summary (e.g., '2+ years of experience in Python and SQL') or clearly list role date ranges.",
        )

    # 6. Length check
    if word_count < 150:
        score -= 12
        _add_suggestion(
            suggestions,
            "High",
            "Length & Depth",
            f"Resume text is very short ({word_count} words).",
            "Expand project and experience bullets to describe tools used, problem solved, and measurable results.",
        )
    elif word_count > 1100:
        score -= 8
        _add_suggestion(
            suggestions,
            "Medium",
            "Length & Depth",
            f"Resume is quite long ({word_count} words).",
            "Trim older or unrelated details to keep the resume concise (ideally 1–2 pages) and focused on the target role.",
        )

    score = max(0, min(100, score))
    suggestions.sort(key=lambda item: PRIORITY_ORDER.get(item["priority"], 99))

    return {
        "readiness_score": score,
        "word_count": word_count,
        "present_sections": present_sections,
        "missing_sections": missing_sections,
        "metrics_count": metrics_count,
        "action_verbs_count": action_verbs_count,
        "weak_phrases": weak_phrases,
        "suggestions": suggestions,
    }


def build_suggested_summary(candidate_profile, matched_skills=None, missing_skills=None):
    """Build a tailored resume summary draft using extracted profile and JD alignment."""
    candidate_profile = candidate_profile or {}
    skills = list(matched_skills or candidate_profile.get("skills") or [])
    education = candidate_profile.get("education") or []
    experience = candidate_profile.get("experience") or []

    top_skills = [skill.title() for skill in skills[:5]]
    skills_phrase = ", ".join(top_skills) if top_skills else "relevant technical tools"

    if experience:
        intro = f"Results-driven professional with {experience[0]} of experience"
    elif education:
        intro = f"{education[0].upper()} graduate"
    else:
        intro = "Motivated technical candidate"

    summary = f"{intro} skilled in {skills_phrase}, focused on building reliable, data-driven solutions."

    if missing_skills:
        priority_gaps = ", ".join(skill.title() for skill in missing_skills[:3])
        summary += (
            f" Actively strengthening hands-on delivery across {priority_gaps} "
            "to align directly with role requirements."
        )

    return summary


def generate_improvement_plan(
    resume_text,
    candidate_profile=None,
    job_description=None,
    ats_score=None,
    matched_skills=None,
    missing_skills=None,
    skill_importance=None,
    semantic_similarity=None,
):
    """
    Generate a complete deterministic resume improvement plan combining
    structural resume audit with optional job-description-tailored changes.
    """
    audit = audit_resume_structure(resume_text, candidate_profile)
    suggestions = list(audit["suggestions"])

    matched_skills = list(matched_skills or [])
    missing_skills = list(missing_skills or [])
    skill_importance = skill_importance or {}

    if job_description and job_description.strip():
        # Prioritize missing skills by JD importance
        high_priority_missing = []
        other_missing = []

        for skill in missing_skills:
            info = skill_importance.get(skill.lower(), {})
            if info.get("importance") in ("High", "Medium"):
                high_priority_missing.append(skill)
            else:
                other_missing.append(skill)

        if high_priority_missing:
            _add_suggestion(
                suggestions,
                "High",
                "JD Skill Alignment",
                f"High-priority JD skills missing from your resume: {', '.join(s.title() for s in high_priority_missing)}.",
                "If you have experience with these skills, add them to your Skills section AND show where you used them in a Project or Experience bullet.",
            )

        if other_missing:
            _add_suggestion(
                suggestions,
                "Medium",
                "JD Skill Alignment",
                f"Additional JD skills not detected: {', '.join(s.title() for s in other_missing)}.",
                "Review whether you have hands-on familiarity with any of these tools and incorporate genuine ones into relevant project bullets.",
            )

        # Compare keyword ATS score vs TF-IDF semantic similarity
        if ats_score is not None and semantic_similarity is not None:
            if ats_score >= 70 and semantic_similarity < 35:
                _add_suggestion(
                    suggestions,
                    "Medium",
                    "Context Alignment",
                    f"Skill match is strong ({ats_score}%), but contextual similarity is low ({semantic_similarity}%).",
                    "Mirror the domain phrasing and responsibilities from the job description in your bullet points rather than only listing skills.",
                )
            elif ats_score < 50 and semantic_similarity >= 40:
                _add_suggestion(
                    suggestions,
                    "High",
                    "ATS Keyword Visibility",
                    f"Your background is contextually relevant ({semantic_similarity}% similarity), but your ATS skill score is low ({ats_score}%).",
                    "Use the exact skill names mentioned in the job description instead of synonyms or abbreviations so automated filters recognize them.",
                )
            elif ats_score < 50:
                _add_suggestion(
                    suggestions,
                    "High",
                    "Role Fit",
                    f"Overall ATS match is low ({ats_score}%).",
                    "Tailor your summary and top 2–3 projects specifically toward the core requirements of this role before applying.",
                )

    suggestions.sort(key=lambda item: PRIORITY_ORDER.get(item["priority"], 99))

    return {
        "audit": audit,
        "suggestions": suggestions,
        "suggested_summary": build_suggested_summary(
            candidate_profile,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
        ),
    }


def generate_ai_resume_suggestions(
    resume_text,
    job_description=None,
    matched_skills=None,
    missing_skills=None,
    audit_result=None,
    api_key=None,
    model_name="gemini-2.5-flash",
):
    """
    Generate LLM-powered resume rewrite suggestions using Gemini when an API key
    is available, falling back cleanly to deterministic suggestions otherwise.
    """
    resolved_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()

    if not resolved_key:
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": "No GEMINI_API_KEY provided. Showing deterministic improvement suggestions.",
        }

    try:
        import google.generativeai as genai
    except ImportError:
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": "google-generativeai package is not installed. Showing deterministic suggestions.",
        }

    matched_str = ", ".join(matched_skills or []) or "None"
    missing_str = ", ".join(missing_skills or []) or "None"
    missing_sections = ", ".join((audit_result or {}).get("missing_sections") or []) or "None"

    jd_section = (
        f"\nTarget Job Description:\n{job_description.strip()[:3000]}\n"
        if job_description and job_description.strip()
        else "\nNo specific job description provided; optimize for general ATS readiness.\n"
    )

    prompt = (
        "You are an expert ATS resume coach. Based ONLY on the resume below (do not invent fake jobs, degrees, or skills), "
        "provide concise, practical improvements in Markdown with these exact sections:\n"
        "1. **Suggested Professional Summary** (2-3 lines tailored to the candidate's real background)\n"
        "2. **Bullet Point Upgrades** (pick 2-3 weak or vague lines from the resume and rewrite them with strong action verbs and placeholders like [X%] where metrics are missing)\n"
        "3. **Priority Fixes** (3 concrete edits to improve ATS score and clarity)\n\n"
        f"Matched Skills: {matched_str}\n"
        f"Missing JD Skills: {missing_str}\n"
        f"Missing Standard Sections: {missing_sections}\n"
        f"{jd_section}\n"
        f"Resume Text:\n{(resume_text or '').strip()[:6000]}"
    )

    try:
        genai.configure(api_key=resolved_key)
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        text = getattr(response, "text", None)

        if not text or not text.strip():
            return {
                "source": "deterministic",
                "ai_text": None,
                "error": "Gemini returned an empty response. Falling back to deterministic suggestions.",
            }

        return {
            "source": "gemini",
            "ai_text": text.strip(),
            "error": None,
        }

    except Exception as error:
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": f"Gemini request failed ({error}). Showing deterministic suggestions.",
        }
