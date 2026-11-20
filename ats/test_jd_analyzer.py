from ats.jd_analyzer import extract_jd_skills

def test_extracts_skills_from_job_description():
    job_description = """
    We need a Data Scientist experienced in Python, Pandas,
    NumPy, SQL and Machine Learning.
    TensorFlow and Power BI are preferred.
    """

    skills = extract_jd_skills(job_description)
    normalized_skills = {skill.lower() for skill in skills}

    assert normalized_skills
    assert "python" in normalized_skills
    assert "sql" in normalized_skills


def test_empty_job_description_does_not_crash():
    skills = extract_jd_skills("")

    assert skills is not None
