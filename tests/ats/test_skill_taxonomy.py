
import pytest

from ats.skill_taxonomy import get_skill_category, categorize_skills


@pytest.mark.parametrize(
    "skill, expected_category",
    [
        ("machine learning", "machine learning"),
        ("scikit-learn", "machine learning"),
        ("tensorflow", "deep learning"),
        ("pytorch", "deep learning"),
        ("pandas", "data analysis"),
        ("numpy", "data analysis"),
        ("matplotlib", "data visualization"),
        ("seaborn", "data visualization"),
        ("power bi", "data visualization"),
        ("sql", "database"),
        ("mysql", "database"),
        ("postgresql", "database"),
        ("mongodb", "database"),
        ("python", "programming"),
        ("java", "programming"),
        ("javascript", "programming"),
        ("streamlit", "application development"),
        ("flask", "application development"),
        ("django", "application development"),
        ("natural language processing", "nlp"),
        ("computer vision", "computer vision"),
    ],
)
def test_get_skill_category(skill, expected_category):
    assert get_skill_category(skill) == expected_category


def test_skill_category_is_case_insensitive():
    assert get_skill_category("PYTHON") == "programming"


def test_skill_category_strips_whitespace():
    assert get_skill_category("  pandas  ") == "data analysis"


def test_unknown_skill_returns_other():
    assert get_skill_category("unknown-tool") == "other"


def test_categorize_skills_groups_skills_correctly():
    result = categorize_skills(
        ["python", "machine learning", "scikit-learn", "pandas", "tensorflow"]
    )

    assert result == {
        "programming": ["python"],
        "machine learning": ["machine learning", "scikit-learn"],
        "data analysis": ["pandas"],
        "deep learning": ["tensorflow"],
    }


def test_categorize_skills_keeps_unknown_skills():
    result = categorize_skills(["python", "unknown-tool"])

    assert result == {
        "programming": ["python"],
        "other": ["unknown-tool"],
    }


def test_categorize_empty_list():
    assert categorize_skills([]) == {}
