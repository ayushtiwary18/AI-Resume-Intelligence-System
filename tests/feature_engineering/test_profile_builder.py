from feature_engineering.profile_builder import build_candidate_profile


def test_build_candidate_profile():
    profile = build_candidate_profile(
        name="Ayush Tiwary",
        email="ayush@example.com",
        phone="9876543210",
        skills=["Python", "ML", "NLP", "Python", "PowerBI"],
        education=["B.Tech"],
        experience=["2 Years"]
    )

    assert profile["name"] == "Ayush Tiwary"
    assert profile["email"] == "ayush@example.com"
    assert profile["phone"] == "9876543210"

    assert profile["skills"] == [
        "machine learning",
        "natural language processing",
        "power bi",
        "python"
    ]

    assert profile["education"] == ["B.Tech"]
    assert profile["experience"] == ["2 Years"]

    assert "programming" in profile["skill_categories"]
    assert "machine learning" in profile["skill_categories"]


def test_empty_candidate_profile():
    profile = build_candidate_profile()

    assert profile["name"] is None
    assert profile["email"] is None
    assert profile["phone"] is None
    assert profile["skills"] == []
    assert profile["education"] == []
    assert profile["experience"] == []
    assert profile["skill_categories"] == {}


def test_unknown_skills_are_preserved():
    profile = build_candidate_profile(
        skills=["Python", "Kubernetes", "Docker"]
    )

    assert "kubernetes" in profile["skills"]
    assert "docker" in profile["skills"]
