
from ats.relevant_resume_text import build_relevant_resume_text


def test_includes_skills_education_experience_and_resume_content():
    result = build_relevant_resume_text(
        "Built machine learning projects.",
        ["Python", "SQL"],
        ["B.Tech Computer Science"],
        ["Data Science Internship"]
    )

    assert "Skills: Python, SQL" in result
    assert "Education: B.Tech Computer Science" in result
    assert "Experience: Data Science Internship" in result
    assert "Resume Content: Built machine learning projects." in result


def test_empty_sections_return_empty_string():
    result = build_relevant_resume_text("", [], [], [])

    assert result == ""


def test_only_provided_sections_are_included():
    result = build_relevant_resume_text(
        "",
        ["Python"],
        [],
        []
    )

    assert result == "Skills: Python"
    assert "Education:" not in result
    assert "Experience:" not in result
    assert "Resume Content:" not in result
