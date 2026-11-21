from ats.skill_normalizer import normalize_skills
from ats.skill_taxonomy import categorize_skills


def build_candidate_profile(
    name=None,
    email=None,
    phone=None,
    skills=None,
    education=None,
    experience=None
):
    """
    Build a structured candidate profile from extracted resume data.
    """

    normalized_skills = normalize_skills(skills or [])

    skill_categories = categorize_skills(
        normalized_skills
    )

    profile = {
        "name": name,
        "email": email,
        "phone": phone,
        "skills": normalized_skills,
        "education": education or [],
        "experience": experience or [],
        "skill_categories": skill_categories
    }

    return profile
