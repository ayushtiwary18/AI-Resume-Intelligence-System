SKILL_CATEGORIES = {
    "machine learning": "machine learning",
    "scikit-learn": "machine learning",
    "tensorflow": "deep learning",
    "pytorch": "deep learning",

    "pandas": "data analysis",
    "numpy": "data analysis",
    "matplotlib": "data visualization",
    "seaborn": "data visualization",
    "power bi": "data visualization",

    "sql": "database",
    "mysql": "database",
    "postgresql": "database",
    "mongodb": "database",

    "python": "programming",
    "java": "programming",
    "javascript": "programming",

    "streamlit": "application development",
    "flask": "application development",
    "django": "application development",

    "natural language processing": "nlp",
    "computer vision": "computer vision",
}


def get_skill_category(skill):
    """
    Return the category of a normalized skill.
    """

    skill = skill.lower().strip()

    return SKILL_CATEGORIES.get(
        skill,
        "other"
    )


def categorize_skills(skills):
    """
    Group skills by their broader category.
    """

    categories = {}

    for skill in skills:

        category = get_skill_category(skill)

        if category not in categories:
            categories[category] = []

        categories[category].append(skill)

    return categories