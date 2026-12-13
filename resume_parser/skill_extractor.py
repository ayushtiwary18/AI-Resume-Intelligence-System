import re


SKILLS = [
    "python",
    "java",
    "c++",
    "c#",
    "sql",
    "mysql",
    "sqlite",
    "mongodb",
    "html",
    "css",
    "javascript",
    "django",
    "react.js",
    "vue.js",
    "machine learning",
    "deep learning",
    "data science",
    "data analysis",
    "natural language processing",
    "nlp",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "keras",
    "power bi",
    "tableau",
    "excel",
    "streamlit",
    "git",
    "github",
    "docker",
    "typescript",
    "postgresql",
    "sklearn",
    "pytorch",
    "artificial intelligence",
    "computer vision",
    "aws",
    "azure",
    "gcp",
    "kubernetes",
    "flask",
    "react"
]


def extract_skills(text):

    if not text:
        return []

    text = text.lower()
    found_skills = []

    for skill in SKILLS:

        pattern = (
            r"(?<![a-z0-9_])"
            + re.escape(skill)
            + r"(?![a-z0-9_])"
        )

        if re.search(pattern, text):
            found_skills.append(skill)

    return found_skills
