
import pytest

from ats.skill_normalizer import normalize_skill, normalize_skills


@pytest.mark.parametrize(
    "skill, expected",
    [
        ("ML", "machine learning"),
        ("machine-learning", "machine learning"),
        ("machinelearning", "machine learning"),
        ("NLP", "natural language processing"),
        ("Scikit Learn", "scikit-learn"),
        ("sklearn", "scikit-learn"),
        ("Postgres", "postgresql"),
        ("PowerBI", "power bi"),
        ("TF", "tensorflow"),
        ("JS", "javascript"),
        ("ReactJS", "react"),
        ("Python", "python"),
    ],
)
def test_normalize_skill_aliases(skill, expected):
    assert normalize_skill(skill) == expected


def test_normalize_skill_removes_surrounding_whitespace():
    assert normalize_skill("  Python  ") == "python"


def test_normalize_skills_removes_duplicates():
    result = normalize_skills(["Python", "python", "PYTHON", "ML", "ml"])

    assert result == ["machine learning", "python"]


def test_normalize_skills_returns_sorted_list():
    result = normalize_skills(["SQL", "Python", "Pandas"])

    assert result == ["pandas", "python", "sql"]


def test_normalize_skills_ignores_empty_values():
    result = normalize_skills(["Python", "", "  ", "SQL"])

    assert result == ["python", "sql"]


def test_normalize_skills_with_empty_list():
    assert normalize_skills([]) == []
