
from ats.semantic_matcher import calculate_semantic_similarity


def test_similar_text_returns_positive_similarity():
    resume_text = (
        "Python developer with machine learning and SQL experience."
    )
    job_description = (
        "Seeking a Python developer with machine learning and SQL skills."
    )

    score = calculate_semantic_similarity(resume_text, job_description)

    assert score > 0
    assert score <= 100


def test_empty_text_returns_zero():
    assert calculate_semantic_similarity("", "Python developer") == 0.0
    assert calculate_semantic_similarity("Python developer", "") == 0.0


def test_whitespace_only_text_returns_zero():
    assert calculate_semantic_similarity("   ", "Python developer") == 0.0
    assert calculate_semantic_similarity("Python developer", "   ") == 0.0


def test_unrelated_text_has_lower_similarity():
    related_score = calculate_semantic_similarity(
        "Python machine learning data science",
        "Python machine learning data science"
    )
    unrelated_score = calculate_semantic_similarity(
        "Python machine learning data science",
        "gardening flowers soil plants"
    )

    assert related_score > unrelated_score

def test_text_without_usable_vocabulary_returns_zero():
    score = calculate_semantic_similarity(
        "the and is of",
        "a an the is"
    )

    assert score == 0.0