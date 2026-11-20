from ats.jd_analyzer import extract_jd_skills
from ats.jd_skill_importance import analyze_skill_importance

def test_skill_importance_returns_detected_skills():
    job_description = """
    Strong Python experience is required.
    Python programming and Python development are important.
    SQL and Pandas are also required.
    """

    detected_skills = extract_jd_skills(job_description)
    result = analyze_skill_importance(job_description, detected_skills)

    assert isinstance(result, dict)
    assert result


def test_skill_importance_contains_expected_fields():
    job_description = """
    Python is required. SQL and Pandas are preferred.
    """

    detected_skills = extract_jd_skills(job_description)
    result = analyze_skill_importance(job_description, detected_skills)

    for data in result.values():
        assert "count" in data
        assert "importance" in data
