import re

from ats.hybrid_matcher import calculate_hybrid_match_score
from ats.jd_analyzer import extract_jd_skills
from ats.jd_skill_importance import analyze_skill_importance
from ats.relevant_resume_text import build_relevant_resume_text
from ats.resume_improver import audit_resume_structure, generate_improvement_plan
from ats.scorer import calculate_ats_score
from ats.semantic_matcher import calculate_semantic_similarity
from ats.skill_normalizer import normalize_skills


ROLE_BENCHMARKS = [
    {
        "title": "Data Scientist",
        "description": (
            "Analyze datasets, perform exploratory data analysis, build predictive "
            "machine learning models, evaluate metrics, and communicate insights "
            "using Python, SQL, Pandas, NumPy, Scikit-learn, and data visualization."
        ),
        "required_skills": [
            "python",
            "sql",
            "pandas",
            "numpy",
            "scikit-learn",
            "machine learning",
            "data analysis",
            "power bi",
        ],
    },
    {
        "title": "Machine Learning Engineer",
        "description": (
            "Design, train, deploy, and optimize machine learning and deep learning "
            "models in production using Python, Scikit-learn, TensorFlow, PyTorch, "
            "Docker, Git, and cloud services."
        ),
        "required_skills": [
            "python",
            "machine learning",
            "deep learning",
            "scikit-learn",
            "tensorflow",
            "pytorch",
            "docker",
            "git",
            "aws",
        ],
    },
    {
        "title": "NLP / AI Engineer",
        "description": (
            "Build natural language processing pipelines, text classification, "
            "semantic search, and generative AI applications using Python, NLP, "
            "machine learning, deep learning, PyTorch, and Streamlit."
        ),
        "required_skills": [
            "python",
            "natural language processing",
            "machine learning",
            "deep learning",
            "pytorch",
            "tensorflow",
            "streamlit",
            "sql",
        ],
    },
    {
        "title": "Data Analyst",
        "description": (
            "Clean and query business datasets, build interactive dashboards and "
            "reports, and uncover trends using SQL, Excel, Python, Pandas, Power BI, "
            "and Tableau."
        ),
        "required_skills": [
            "sql",
            "excel",
            "python",
            "pandas",
            "data analysis",
            "power bi",
            "tableau",
        ],
    },
    {
        "title": "Python Backend Developer",
        "description": (
            "Develop backend APIs, database schemas, and scalable web services "
            "using Python, Django, Flask, SQL, PostgreSQL, Docker, and Git."
        ),
        "required_skills": [
            "python",
            "django",
            "flask",
            "sql",
            "postgresql",
            "docker",
            "git",
        ],
    },
    {
        "title": "Full Stack JavaScript Developer",
        "description": (
            "Build responsive web applications and RESTful backends using "
            "JavaScript, TypeScript, React, HTML, CSS, SQL, MongoDB, and Git."
        ),
        "required_skills": [
            "javascript",
            "typescript",
            "react",
            "html",
            "css",
            "sql",
            "mongodb",
            "git",
        ],
    },
    {
        "title": "Cloud & DevOps Engineer",
        "description": (
            "Automate CI/CD pipelines, container orchestration, and cloud "
            "infrastructure across AWS, Azure, GCP, Docker, Kubernetes, Python, and Git."
        ),
        "required_skills": [
            "aws",
            "azure",
            "docker",
            "kubernetes",
            "python",
            "git",
            "github",
        ],
    },
]


def extract_resume_summary_excerpt(resume_text, max_chars=450):
    """
    Extract the candidate's Summary / Objective section if present,
    otherwise return the leading lines of the resume.
    """
    if not resume_text or not resume_text.strip():
        return ""

    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    summary_headers = {
        "summary",
        "professional summary",
        "career summary",
        "objective",
        "career objective",
        "profile",
        "about me",
    }
    stop_headers = {
        "skills",
        "technical skills",
        "experience",
        "work experience",
        "education",
        "projects",
        "certifications",
    }

    collected = []
    in_summary = False

    for line in lines:
        normalized_line = re.sub(r"[:\-]+$", "", line).strip().lower()
        if normalized_line in summary_headers:
            in_summary = True
            continue
        if in_summary:
            if normalized_line in stop_headers:
                break
            collected.append(line)
            if sum(len(item) for item in collected) >= max_chars:
                break

    if collected:
        excerpt = " ".join(collected)
    else:
        excerpt = " ".join(lines[:6])

    if len(excerpt) > max_chars:
        return excerpt[: max_chars - 3].rstrip() + "..."
    return excerpt


def _load_active_db_jobs():
    """Fetch active job postings from SQLite safely."""
    try:
        from database.recruiter_operations import get_all_jobs

        rows = get_all_jobs(status="Active")
    except Exception:
        return []

    jobs = []
    for row in rows:
        raw_skills = row["required_skills"] or ""
        parsed_skills = [s.strip() for s in raw_skills.split(",") if s.strip()]
        jobs.append(
            {
                "title": row["title"],
                "description": row["description"],
                "required_skills": parsed_skills,
                "source": "Recruiter Job",
                "job_id": row["job_id"],
            }
        )
    return jobs


def evaluate_resume_without_jd(
    resume_text,
    candidate_profile=None,
    custom_jobs=None,
    include_db_jobs=True,
    top_n=5,
):
    """
    Calculate an automatic ATS score without requiring a pasted JD by
    combining resume readiness with matching against related benchmark roles
    and active job openings.
    """
    candidate_profile = candidate_profile or {}
    text = (resume_text or "").strip()

    if not text:
        audit = audit_resume_structure("", candidate_profile)
        return {
            "overall_auto_ats_score": 0.0,
            "readiness_score": 0,
            "resume_summary_excerpt": "",
            "best_match": None,
            "top_matches": [],
            "improvement_plan": {
                "audit": audit,
                "suggestions": audit["suggestions"],
                "suggested_summary": "",
            },
        }

    resume_skills = normalize_skills(candidate_profile.get("skills") or [])
    education = candidate_profile.get("education") or []
    experience = candidate_profile.get("experience") or []

    relevant_resume_text = build_relevant_resume_text(
        text,
        resume_skills,
        education,
        experience,
    )
    summary_excerpt = extract_resume_summary_excerpt(text)
    audit = audit_resume_structure(text, candidate_profile)

    candidate_roles = []
    if custom_jobs is not None:
        for job in custom_jobs:
            candidate_roles.append(
                {
                    "title": job["title"],
                    "description": job.get("description", ""),
                    "required_skills": job.get("required_skills", []),
                    "source": job.get("source", "Recruiter Job"),
                }
            )
    elif include_db_jobs:
        candidate_roles.extend(_load_active_db_jobs())

    for benchmark in ROLE_BENCHMARKS:
        candidate_roles.append(
            {
                "title": benchmark["title"],
                "description": benchmark["description"],
                "required_skills": benchmark["required_skills"],
                "source": "Benchmark Role",
            }
        )

    scored_roles = []
    for role in candidate_roles:
        raw_req = role.get("required_skills") or []
        if not raw_req and role.get("description"):
            raw_req = extract_jd_skills(role["description"])
        required_skills = normalize_skills(raw_req)

        ats_score, matched_skills, missing_skills = calculate_ats_score(
            resume_skills,
            required_skills,
        )
        semantic_similarity = calculate_semantic_similarity(
            relevant_resume_text,
            role.get("description", ""),
        )
        hybrid_score = calculate_hybrid_match_score(
            ats_score,
            semantic_similarity,
        )

        scored_roles.append(
            {
                "title": role["title"],
                "source": role.get("source", "Benchmark Role"),
                "description": role.get("description", ""),
                "required_skills": required_skills,
                "ats_score": float(ats_score),
                "semantic_similarity": float(semantic_similarity),
                "hybrid_score": float(hybrid_score),
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
            }
        )

    scored_roles.sort(
        key=lambda r: (r["hybrid_score"], r["ats_score"], len(r["matched_skills"])),
        reverse=True,
    )

    top_matches = scored_roles[:top_n]
    best_match = top_matches[0] if top_matches else None

    if best_match:
        overall_score = round(
            0.6 * best_match["hybrid_score"] + 0.4 * audit["readiness_score"],
            2,
        )
        skill_importance = analyze_skill_importance(
            best_match["description"],
            best_match["required_skills"],
        )
        improvement_plan = generate_improvement_plan(
            resume_text=text,
            candidate_profile=candidate_profile,
            job_description=best_match["description"],
            ats_score=best_match["ats_score"],
            matched_skills=best_match["matched_skills"],
            missing_skills=best_match["missing_skills"],
            skill_importance=skill_importance,
            semantic_similarity=best_match["semantic_similarity"],
        )
    else:
        overall_score = float(audit["readiness_score"])
        improvement_plan = generate_improvement_plan(
            resume_text=text,
            candidate_profile=candidate_profile,
        )

    return {
        "overall_auto_ats_score": overall_score,
        "readiness_score": audit["readiness_score"],
        "resume_summary_excerpt": summary_excerpt,
        "best_match": best_match,
        "top_matches": top_matches,
        "improvement_plan": improvement_plan,
    }
