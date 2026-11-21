import math


def calculate_hybrid_match_score(
    ats_score,
    semantic_similarity,
    skill_weight=0.7,
    semantic_weight=0.3
):
    """
    Calculate a hybrid resume-JD matching score
    using ATS skill matching and semantic similarity.
    """

    try:
        ats_score = float(ats_score)
        semantic_similarity = float(semantic_similarity)
        skill_weight = float(skill_weight)
        semantic_weight = float(semantic_weight)

    except (TypeError, ValueError):
        return 0.0

    values = [
        ats_score,
        semantic_similarity,
        skill_weight,
        semantic_weight
    ]

    if not all(math.isfinite(value) for value in values):
        return 0.0

    if not (0 <= ats_score <= 100):
        return 0.0

    if not (0 <= semantic_similarity <= 100):
        return 0.0

    if skill_weight < 0 or semantic_weight < 0:
        return 0.0

    total_weight = skill_weight + semantic_weight

    if total_weight == 0:
        return 0.0

    hybrid_score = (
        ats_score * skill_weight
        + semantic_similarity * semantic_weight
    ) / total_weight

    return round(hybrid_score, 2)