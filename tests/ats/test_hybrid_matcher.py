import pytest

from ats.hybrid_matcher import calculate_hybrid_match_score


def test_hybrid_score_is_between_zero_and_one_hundred():
    score = calculate_hybrid_match_score(92.86, 52.53)
    assert 0 <= score <= 100


def test_hybrid_score_returns_numeric_result():
    score = calculate_hybrid_match_score(92.86, 52.53)
    assert isinstance(score, (int, float))


def test_hybrid_score_is_higher_when_both_inputs_increase():
    lower_score = calculate_hybrid_match_score(40, 30)
    higher_score = calculate_hybrid_match_score(80, 70)
    assert higher_score > lower_score


@pytest.mark.parametrize(
    "ats_score, semantic_similarity",
    [
        (-1, 50),
        (50, -1),
        (101, 50),
        (50, 101),
    ]
)
def test_invalid_scores_return_zero(ats_score, semantic_similarity):
    assert calculate_hybrid_match_score(
        ats_score,
        semantic_similarity
    ) == 0.0


@pytest.mark.parametrize(
    "skill_weight, semantic_weight",
    [
        (-0.1, 1),
        (1, -0.1),
        (0, 0),
        (-1, -1),
    ]
)
def test_invalid_weights_return_zero(skill_weight, semantic_weight):
    assert calculate_hybrid_match_score(
        80,
        60,
        skill_weight,
        semantic_weight
    ) == 0.0


@pytest.mark.parametrize(
    "ats_score, semantic_similarity",
    [
        ("invalid", 50),
        (50, "invalid"),
        (None, 50),
        (50, None),
    ]
)
def test_non_numeric_scores_return_zero(ats_score, semantic_similarity):
    assert calculate_hybrid_match_score(
        ats_score,
        semantic_similarity
    ) == 0.0