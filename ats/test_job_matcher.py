
from ats.job_matcher import extract_required_skills


def test_extracts_skills_present_in_job_description():
    job_description = """
    We need a Data Scientist with Python, SQL, Pandas,
    Machine Learning and TensorFlow skills.
    """

    skills = extract_required_skills(job_description)
    normalized_skills = {skill.lower() for skill in skills}

    assert "python" in normalized_skills
    assert "sql" in normalized_skills
    assert "pandas" in normalized_skills


def test_does_not_return_skills_absent_from_description():
    job_description = "We need someone with Python and SQL experience."

    skills = extract_required_skills(job_description)
    normalized_skills = {skill.lower() for skill in skills}

    assert "python" in normalized_skills
    assert "sql" in normalized_skills
    assert "tensorflow" not in normalized_skills


def test_empty_description_returns_empty_list():
    assert extract_required_skills("") == []
