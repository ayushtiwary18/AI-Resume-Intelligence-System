
from ats.skill_gap_analyzer import analyze_skill_gap


def test_identifies_matched_and_missing_skills():
    result = analyze_skill_gap(
        ["Python", "Machine Learning", "SQL"],
        ["Python", "Machine Learning", "SQL", "Pandas", "TensorFlow"]
    )

    assert result["matched_skills"] == [
        "machine learning", "python", "sql"
    ]
    assert result["missing_skills"] == ["pandas", "tensorflow"]
    assert result["match_percentage"] == 60.0
    assert result["gap_percentage"] == 40.0


def test_skill_matching_is_case_insensitive():
    result = analyze_skill_gap(
        ["PYTHON", " Sql "],
        ["python", "sql"]
    )

    assert result["matched_skills"] == ["python", "sql"]
    assert result["missing_skills"] == []
    assert result["match_percentage"] == 100.0
    assert result["gap_percentage"] == 0.0


def test_empty_required_skills_returns_zero_percentages():
    result = analyze_skill_gap(["Python"], [])

    assert result == {
        "matched_skills": [],
        "missing_skills": [],
        "match_percentage": 0,
        "gap_percentage": 0
    }


def test_no_matching_skills_means_complete_gap():
    result = analyze_skill_gap(
        ["Java"],
        ["Python", "SQL"]
    )

    assert result["matched_skills"] == []
    assert result["missing_skills"] == ["python", "sql"]
    assert result["match_percentage"] == 0.0
    assert result["gap_percentage"] == 100.0
