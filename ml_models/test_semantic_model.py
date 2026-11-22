import numpy as np

import ml_models.semantic_model as semantic_model


class FakeSemanticModel:

    def encode(self, texts, convert_to_numpy=True):
        return np.array([
            [1.0, 0.0],
            [1.0, 0.0]
        ])


def test_ml_similarity_returns_percentage(monkeypatch):

    monkeypatch.setattr(
        semantic_model,
        "load_semantic_model",
        lambda: FakeSemanticModel()
    )

    score = semantic_model.calculate_ml_similarity(
        "Python machine learning developer",
        "Python machine learning engineer"
    )

    assert score == 100.0


def test_empty_resume_returns_zero():

    score = semantic_model.calculate_ml_similarity(
        "",
        "Python developer"
    )

    assert score == 0.0


def test_empty_job_description_returns_zero():

    score = semantic_model.calculate_ml_similarity(
        "Python developer",
        ""
    )

    assert score == 0.0


def test_whitespace_input_returns_zero():

    score = semantic_model.calculate_ml_similarity(
        "   ",
        "Python developer"
    )

    assert score == 0.0