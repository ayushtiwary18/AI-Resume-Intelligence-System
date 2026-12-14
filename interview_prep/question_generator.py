import re

from ats.jd_analyzer import extract_jd_skills
from ats.skill_gap_analyzer import analyze_skill_gap
from ats.skill_normalizer import normalize_skills
from ml_models.gemini_config import DEFAULT_GEMINI_MODEL, generate_gemini_text


SKILL_QUESTION_BANK = {
    "python": {
        "question": "How do you write memory-efficient, maintainable Python code for data processing or backend services?",
        "talking_points": [
            "Discuss generators/iterators vs. loading full lists in memory",
            "Explain list/dict comprehensions, context managers (`with`), and exception handling",
            "Mention virtual environments, type hints, and modular testing (`pytest`/`unittest`)",
        ],
    },
    "sql": {
        "question": "Walk through how you optimize a slow SQL query and when you use window functions vs. GROUP BY.",
        "talking_points": [
            "Explain indexing, `EXPLAIN` plans, and avoiding `SELECT *` or unnecessary subqueries",
            "Contrast `ROW_NUMBER()` / `RANK()` / `OVER()` with `GROUP BY` aggregations",
            "Discuss `INNER`, `LEFT`, and `FULL` joins and handling `NULL` values carefully",
        ],
    },
    "pandas": {
        "question": "How do you handle missing values, duplicates, and large-dataframe performance bottlenecks in Pandas?",
        "talking_points": [
            "Compare imputation (`fillna`), dropping (`dropna`), and flagging missingness",
            "Mention vectorized operations instead of `.iterrows()` or `.apply()` loops",
            "Discuss memory reduction via `astype()` downcasting and `merge` vs. `concat`",
        ],
    },
    "numpy": {
        "question": "Why are NumPy arrays faster than Python lists, and how does broadcasting work?",
        "talking_points": [
            "Explain contiguous typed memory blocks and C-level vectorized operations",
            "Give a concrete example of shape alignment in broadcasting",
        ],
    },
    "scikit-learn": {
        "question": "How do you prevent data leakage when building a Scikit-learn preprocessing and modeling pipeline?",
        "talking_points": [
            "Split train/test BEFORE fitting scalers, encoders, or imputers",
            "Use `Pipeline` and `ColumnTransformer` inside cross-validation (`cross_val_score` / `GridSearchCV`)",
        ],
    },
    "machine learning": {
        "question": "How do you choose evaluation metrics for an imbalanced classification problem and diagnose overfitting?",
        "talking_points": [
            "Explain why accuracy misleads on imbalanced data vs. Precision, Recall, F1, PR-AUC, and ROC-AUC",
            "Compare train vs. validation error, regularization, cross-validation, and feature pruning",
        ],
    },
    "deep learning": {
        "question": "What causes vanishing/exploding gradients in deep neural networks, and how do you mitigate them?",
        "talking_points": [
            "Mention ReLU-family activations, batch/layer normalization, residual connections, and gradient clipping",
            "Discuss learning rate scheduling and early stopping",
        ],
    },
    "tensorflow": {
        "question": "How do you structure a TensorFlow/Keras training workflow with callbacks, validation, and model saving?",
        "talking_points": [
            "Mention `tf.data` pipelines, `EarlyStopping`, `ModelCheckpoint`, and SavedModel/Keras export",
        ],
    },
    "pytorch": {
        "question": "Explain the core PyTorch training loop (`zero_grad`, `backward`, `step`) and `model.train()` vs. `model.eval()`.",
        "talking_points": [
            "Explain why gradients accumulate if `zero_grad()` is omitted",
            "Note Dropout and BatchNorm behavior differences in `eval()` + `torch.no_grad()`",
        ],
    },
    "natural language processing": {
        "question": "Compare TF-IDF representations with transformer embeddings (like MiniLM/BERT) for text matching tasks.",
        "talking_points": [
            "TF-IDF captures exact term importance fast and transparently, but misses synonyms/context",
            "Sentence embeddings capture semantic similarity and paraphrasing, at higher compute cost",
        ],
    },
    "computer vision": {
        "question": "How do data augmentation and transfer learning help when training computer vision models on small datasets?",
        "talking_points": [
            "Discuss freezing early pretrained backbone layers vs. fine-tuning higher layers",
            "Explain geometric/color augmentations and avoiding label-altering transforms",
        ],
    },
    "power bi": {
        "question": "How do you design a clean data model in Power BI, and what is the difference between calculated columns and DAX measures?",
        "talking_points": [
            "Prefer star schema relationships over flat single tables",
            "Calculated columns are computed at refresh and stored; measures evaluate dynamically at query/filter context",
        ],
    },
    "tableau": {
        "question": "When would you use LOD (Level of Detail) expressions in Tableau, and how do filters execute in order?",
        "talking_points": [
            "Contrast `FIXED`, `INCLUDE`, and `EXCLUDE` LOD calculations",
            "Mention Tableau's order of operations (extract/data source/context/dimension/measure filters)",
        ],
    },
    "django": {
        "question": "How does Django's ORM prevent N+1 query issues, and how does the request-response middleware lifecycle work?",
        "talking_points": [
            "Explain `select_related` (foreign key joins) vs. `prefetch_related` (many-to-many)",
            "Describe URL routing, middleware, views, models, and CSRF protection",
        ],
    },
    "flask": {
        "question": "How do you structure a production Flask API using Blueprints, error handlers, and request validation?",
        "talking_points": [
            "Discuss application factory pattern, Blueprints, input validation, and WSGI/Gunicorn",
        ],
    },
    "streamlit": {
        "question": "How does Streamlit's execution model work, and how do you avoid recomputing heavy ML models on every UI interaction?",
        "talking_points": [
            "Explain top-to-bottom script reruns on widget interaction",
            "Mention `st.session_state`, `@st.cache_data`, and `@st.cache_resource`",
        ],
    },
    "javascript": {
        "question": "Explain how the JavaScript event loop handles microtasks (Promises) vs. macrotasks (`setTimeout`).",
        "talking_points": [
            "Describe call stack, Web APIs, microtask queue priority, and `async/await` error handling",
        ],
    },
    "typescript": {
        "question": "When do you prefer `interface` vs. `type`, and how do union types and generics prevent runtime bugs?",
        "talking_points": [
            "Explain discriminated unions, type narrowing, and avoiding `any` with `unknown`",
        ],
    },
    "react": {
        "question": "How do you manage state and side effects cleanly in React without causing unnecessary re-renders?",
        "talking_points": [
            "Discuss `useState`, `useEffect` dependency arrays & cleanup, lifting state up, and `useMemo`/`useCallback`",
        ],
    },
    "docker": {
        "question": "How do you write an efficient multi-stage Dockerfile and keep container images small and secure?",
        "talking_points": [
            "Explain layer caching order (`requirements.txt` before source copy), `.dockerignore`, and non-root users",
        ],
    },
    "kubernetes": {
        "question": "Explain the relationship between a Pod, Deployment, and Service in Kubernetes, plus liveness vs. readiness probes.",
        "talking_points": [
            "Readiness controls traffic routing; liveness restarts stuck containers",
        ],
    },
    "aws": {
        "question": "How do you design a secure, cost-aware workflow on AWS using IAM roles, S3, and compute services (EC2/Lambda/ECS)?",
        "talking_points": [
            "Emphasize least-privilege IAM policies, no hardcoded credentials, and S3 lifecycle rules",
        ],
    },
    "postgresql": {
        "question": "What indexing strategies and transaction isolation considerations matter most in PostgreSQL?",
        "talking_points": [
            "Mention B-tree vs. GIN indexes, `EXPLAIN ANALYZE`, and ACID/MVCC basics",
        ],
    },
    "git": {
        "question": "When would you use `git rebase` vs. `git merge`, and how do you recover from a bad commit safely?",
        "talking_points": [
            "Explain linear history vs. merge commits, never rebasing shared branches, and `git revert` vs. `git reset`",
        ],
    },
}


def _skill_question_entry(skill):
    """Build a technical interview question entry for a given normalized skill."""
    key = skill.lower().strip()
    if key in SKILL_QUESTION_BANK:
        item = SKILL_QUESTION_BANK[key]
        return {
            "category": "Technical (Your Resume)",
            "focus": skill.title(),
            "question": item["question"],
            "why_asked": f"Verifies practical depth in {skill.title()}, which is listed on your resume.",
            "talking_points": item["talking_points"],
        }

    return {
        "category": "Technical (Your Resume)",
        "focus": skill.title(),
        "question": (
            f"Describe a real project where you used {skill.title()}: "
            f"what problem did it solve, what alternatives did you consider, and what trade-offs did you observe?"
        ),
        "why_asked": f"Confirms hands-on experience beyond keyword familiarity with {skill.title()}.",
        "talking_points": [
            f"State the concrete goal and why {skill.title()} was chosen",
            "Explain one technical challenge or limitation you solved",
            "Share the measurable outcome or performance result",
        ],
    }


def _gap_question_entry(skill):
    """Build a readiness question for a JD-required skill missing from the resume."""
    return {
        "category": "Skill-Gap Readiness",
        "focus": skill.title(),
        "question": (
            f"This role asks for {skill.title()}, which isn't highlighted on your resume. "
            f"What foundational concepts do you know, and how does your existing stack transfer to picking up {skill.title()} quickly?"
        ),
        "why_asked": f"Tests honesty, conceptual fundamentals, and ramp-up speed on {skill.title()}.",
        "talking_points": [
            f"Be transparent about current depth in {skill.title()} without bluffing",
            "Connect it to a similar tool/concept you already used in production or projects",
            "Explain a concrete step you have taken or would take in week 1 to close the gap",
        ],
    }


def _extract_project_or_experience_bullets(resume_text, max_items=3):
    """Pull a few substantive lines from the resume to anchor project questions."""
    if not resume_text:
        return []

    candidates = []
    for raw_line in resume_text.splitlines():
        line = raw_line.strip("•-* \t")
        if len(line.split()) >= 6 and "@" not in line and not re.search(r"^\+?\d[\d\s-]{7,}$", line):
            candidates.append(line)

    # Prefer lines with action verbs or metrics
    scored = sorted(
        candidates,
        key=lambda l: (bool(re.search(r"\d+%|\d+\+", l)), len(l)),
        reverse=True,
    )
    return scored[:max_items]


def generate_interview_prep(
    resume_text,
    candidate_profile=None,
    job_description=None,
    role_title=None,
    max_questions_per_section=4,
):
    """
    Generate structured interview preparation questions and talking points
    grounded in the candidate's resume and an optional job description.
    """
    candidate_profile = candidate_profile or {}
    text = (resume_text or "").strip()

    resume_skills = normalize_skills(candidate_profile.get("skills") or [])
    education = candidate_profile.get("education") or []
    experience = candidate_profile.get("experience") or []

    jd_text = (job_description or "").strip()
    if jd_text:
        jd_skills = normalize_skills(extract_jd_skills(jd_text))
        gap = analyze_skill_gap(resume_skills, jd_skills)
        focus_skills = gap["matched_skills"] or resume_skills
        gap_skills = gap["missing_skills"]
    else:
        jd_skills = []
        focus_skills = resume_skills
        gap_skills = []

    technical_questions = [
        _skill_question_entry(skill)
        for skill in focus_skills[:max_questions_per_section]
    ]

    gap_questions = [
        _gap_question_entry(skill)
        for skill in gap_skills[:max_questions_per_section]
    ]

    # Resume deep-dive questions
    resume_deep_dive = []
    sample_bullets = _extract_project_or_experience_bullets(text, max_items=2)

    for bullet in sample_bullets:
        snippet = bullet if len(bullet) <= 110 else bullet[:107].rstrip() + "..."
        resume_deep_dive.append(
            {
                "category": "Resume Deep-Dive",
                "focus": "Project / Experience Verification",
                "question": (
                    f"Your resume mentions: \"{snippet}\" — walk me through the end-to-end architecture, "
                    "your individual contribution, and how you validated the results."
                ),
                "why_asked": "Interviewers almost always pick specific resume lines to test ownership and technical depth.",
                "talking_points": [
                    "Clarify what YOU personally built vs. what the team/tutorial provided",
                    "Explain data/input assumptions, edge cases, and failure modes",
                    "Quantify the before-and-after impact or accuracy/latency improvement",
                ],
            }
        )

    if not resume_deep_dive and text:
        resume_deep_dive.append(
            {
                "category": "Resume Deep-Dive",
                "focus": "End-to-End Project Walkthrough",
                "question": (
                    "Pick the strongest project on your resume and walk through the problem statement, "
                    "tech stack choices, biggest bug or bottleneck, and final outcome."
                ),
                "why_asked": "Tests structured technical storytelling and ownership.",
                "talking_points": [
                    "Context & problem (20%), architecture & trade-offs (50%), results & learnings (30%)",
                ],
            }
        )

    if experience:
        resume_deep_dive.append(
            {
                "category": "Resume Deep-Dive",
                "focus": f"Experience ({experience[0]})",
                "question": (
                    f"Across your {experience[0]} of experience, what is one technical decision you would "
                    "make differently today and why?"
                ),
                "why_asked": "Signals engineering maturity, self-awareness, and growth.",
                "talking_points": [
                    "Pick a genuine trade-off (e.g., simplicity vs. scalability, schema design, testing)",
                    "Explain what you learned and how you applied it later",
                ],
            }
        )
    elif education:
        resume_deep_dive.append(
            {
                "category": "Resume Deep-Dive",
                "focus": f"Academic Foundation ({education[0].upper()})",
                "question": (
                    f"How have your {education[0].upper()} coursework and academic projects prepared you "
                    "for production engineering challenges?"
                ),
                "why_asked": "Bridges academic foundations with real-world engineering constraints.",
                "talking_points": [
                    "Connect fundamentals (algorithms, databases, statistics) to a practical project",
                ],
            }
        )

    # Behavioral & Role-fit questions
    target_label = role_title or ("this role" if jd_text else "your target role")
    behavioral_questions = [
        {
            "category": "Behavioral & Role-Fit",
            "focus": "STAR — Debugging / Problem Solving",
            "question": (
                "Tell me about a time a model, query, or application failed unexpectedly right before a deadline. "
                "How did you isolate the root cause and resolve it?"
            ),
            "why_asked": "Assesses composure, systematic debugging, and communication under pressure.",
            "talking_points": [
                "Use STAR: Situation, Task, Action (your exact diagnostic steps), Result",
                "Mention any safeguard or test you added afterward to prevent recurrence",
            ],
        },
        {
            "category": "Behavioral & Role-Fit",
            "focus": "STAR — Communication & Stakeholders",
            "question": (
                f"In {target_label}, how have you explained a complex technical trade-off or metric "
                "to a non-technical teammate or stakeholder?"
            ),
            "why_asked": "Tests whether you can translate technical outputs into business decisions.",
            "talking_points": [
                "Focus on business impact rather than jargon",
                "Share how you verified alignment on the final decision",
            ],
        },
        {
            "category": "Behavioral & Role-Fit",
            "focus": "Role Motivation & Fit",
            "question": (
                f"Why are you interested in {target_label}, and which part of the stack or problem space "
                "are you most excited to contribute to in your first 90 days?"
            ),
            "why_asked": "Checks intentionality and whether your strengths match the role's priorities.",
            "talking_points": [
                "Tie 2–3 of your matched skills directly to the role's core deliverables",
            ],
        },
    ]

    return {
        "focus_skills": focus_skills,
        "gap_skills": gap_skills,
        "jd_skills": jd_skills,
        "technical_questions": technical_questions,
        "gap_questions": gap_questions,
        "resume_deep_dive": resume_deep_dive[:max_questions_per_section],
        "behavioral_questions": behavioral_questions[:max_questions_per_section],
    }


def evaluate_practice_answer(question, user_answer, expected_points=None):
    """
    Provide deterministic rubric feedback on a candidate's practice interview answer.
    """
    answer = (user_answer or "").strip()
    expected_points = expected_points or []

    if not answer:
        return {
            "score": 0,
            "word_count": 0,
            "feedback": ["Please enter an answer to receive feedback."],
        }

    words = answer.split()
    word_count = len(words)
    answer_lower = answer.lower()

    score = 40
    feedback = []

    if word_count < 25:
        score -= 15
        feedback.append(
            f"Your answer is brief ({word_count} words). Aim for ~60–150 words covering context, technical steps, and results."
        )
    elif word_count <= 220:
        score += 20
        feedback.append(f"Good response length ({word_count} words) — concise yet detailed.")
    else:
        score += 10
        feedback.append(f"Detailed response ({word_count} words). Watch pacing so key takeaways stay crisp.")

    # Check for measurable outcomes / examples
    if re.search(r"\d+%|\d+\+|\b(?:example|project|built|implemented|reduced|improved|optimized)\b", answer_lower):
        score += 20
        feedback.append("Strong specificity: includes concrete actions or measurable outcomes.")
    else:
        feedback.append("Add a concrete example, tool name, or measurable result (e.g., latency/accuracy gain) to strengthen credibility.")

    # Check coverage of talking point keywords
    stop_words = {"the", "and", "for", "with", "that", "this", "from", "your", "when", "what", "how", "into", "using"}
    point_tokens = set()
    for point in expected_points:
        for token in re.findall(r"[a-zA-Z0-9_+#.-]{4,}", point.lower()):
            if token not in stop_words:
                point_tokens.add(token)

    if point_tokens:
        covered = [tok for tok in point_tokens if tok in answer_lower]
        coverage_ratio = len(covered) / len(point_tokens)
        score += round(coverage_ratio * 20)
        if coverage_ratio >= 0.3:
            feedback.append("Good coverage of key interviewer talking points.")
        else:
            feedback.append("Consider weaving in more of the suggested talking points below.")
    else:
        score += 10

    score = max(0, min(100, score))
    return {
        "score": score,
        "word_count": word_count,
        "feedback": feedback,
    }


def generate_ai_interview_prep(
    resume_text,
    job_description=None,
    matched_skills=None,
    missing_skills=None,
    api_key=None,
    model_name=DEFAULT_GEMINI_MODEL,
):
    """
    Generate customized mock interview questions and sample answer frameworks
    via Gemini when an API key is available, falling back cleanly otherwise.
    """
    matched_str = ", ".join(matched_skills or []) or "None"
    missing_str = ", ".join(missing_skills or []) or "None"
    jd_block = (
        f"\nTarget Job Description:\n{job_description.strip()[:3000]}\n"
        if job_description and job_description.strip()
        else "\nNo specific JD provided; tailor questions to the candidate's strongest roles and projects.\n"
    )

    prompt = (
        "You are a senior technical interviewer. Using the resume (and job description if provided), "
        "create a concise, realistic interview preparation guide in Markdown:\n"
        "1. **3 Role-Specific Technical Questions** (grounded in the candidate's real projects/skills, with brief answer hints)\n"
        "2. **2 Resume Deep-Dive Follow-Ups** (challenging claims or metrics directly from the resume)\n"
        "3. **2 Skill-Gap / Behavioral Questions** (with STAR/bridging guidance)\n\n"
        f"Matched Skills: {matched_str}\n"
        f"Gap Skills: {missing_str}\n"
        f"{jd_block}\n"
        f"Resume Text:\n{(resume_text or '').strip()[:6000]}"
    )

    return generate_gemini_text(
        prompt=prompt,
        api_key=api_key,
        model_name=model_name,
        fallback_message="Using deterministic interview prep above.",
    )


def evaluate_practice_answer_with_ai(
    question,
    user_answer,
    expected_points=None,
    api_key=None,
    model_name=DEFAULT_GEMINI_MODEL,
):
    """
    Provide Gemini-powered feedback on a candidate's practice interview answer,
    falling back cleanly if no API key is set.
    """
    if not user_answer or not user_answer.strip():
        return {
            "source": "deterministic",
            "ai_text": None,
            "error": "Write a practice answer first before requesting AI feedback.",
        }

    points_block = "\n".join(f"- {p}" for p in (expected_points or [])) or "None"
    prompt = (
        "You are a constructive technical interview coach. Evaluate the candidate's practice answer concisely in Markdown:\n"
        "- **What Worked Well** (1-2 bullets)\n"
        "- **What Is Missing or Vague** (1-2 bullets)\n"
        "- **Stronger 3-Sentence Sample Upgrade** (rewritten in first person)\n\n"
        f"Interview Question: {question}\n"
        f"Key Points Expected:\n{points_block}\n\n"
        f"Candidate Answer:\n{user_answer.strip()[:2500]}"
    )

    return generate_gemini_text(
        prompt=prompt,
        api_key=api_key,
        model_name=model_name,
        fallback_message="Showing deterministic rubric feedback above.",
    )
