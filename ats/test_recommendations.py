
from ats.recommendations import generate_recommendations


def test_low_score_generates_low_match_recommendation():
    recommendations = generate_recommendations(40, [], [])

    assert any(
        "low skill match" in recommendation.lower()
        for recommendation in recommendations
    )


def test_moderate_score_generates_moderate_match_recommendation():
    recommendations = generate_recommendations(60, [], [])

    assert any(
        "moderate skill match" in recommendation.lower()
        for recommendation in recommendations
    )


def test_high_score_generates_strong_match_recommendation():
    recommendations = generate_recommendations(85, [], [])

    assert any(
        "strong skill match" in recommendation.lower()
        for recommendation in recommendations
    )


def test_missing_skills_are_included_in_recommendations():
    recommendations = generate_recommendations(
        60,
        ["python"],
        ["tensorflow", "pandas"]
    )

    combined = " ".join(recommendations).lower()

    assert "tensorflow" in combined
    assert "pandas" in combined


def test_matched_skills_generate_positive_recommendation():
    recommendations = generate_recommendations(
        60,
        ["python"],
        []
    )

    assert any(
        "already contains" in recommendation.lower()
        for recommendation in recommendations
    )
