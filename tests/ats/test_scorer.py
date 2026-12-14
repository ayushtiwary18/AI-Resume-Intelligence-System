
from ats.scorer import calculate_ats_score


def test_calculates_weighted_ats_score():
    score, matched, missing = calculate_ats_score(
        ["Python", "SQL", "Pandas", "Machine Learning"],
        ["Python", "SQL", "Pandas", "Machine Learning", "TensorFlow"]
    )

    # Weights: 3 + 2 + 2 + 3 matched out of 12 total.
    assert score == 83.33
    assert matched == ["machine learning", "pandas", "python", "sql"]
    assert missing == ["tensorflow"]


def test_skill_matching_is_case_insensitive():
    score, matched, missing = calculate_ats_score(
        ["PYTHON", " Sql "],
        ["python", "sql"]
    )

    assert score == 100.0
    assert matched == ["python", "sql"]
    assert missing == []


def test_empty_required_skills_returns_zero_score():
    score, matched, missing = calculate_ats_score(
        ["Python"],
        []
    )

    assert score == 0
    assert matched == []
    assert missing == []


def test_no_matching_skills_returns_zero_score():
    score, matched, missing = calculate_ats_score(
        ["Java"],
        ["Python", "SQL"]
    )

    assert score == 0
    assert matched == []
    assert missing == ["python", "sql"]
