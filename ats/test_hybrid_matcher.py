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
