from ats.skill_taxonomy import (
    get_skill_category,
    categorize_skills
)


skills = [
    "python",
    "machine learning",
    "scikit-learn",
    "pandas",
    "numpy",
    "sql",
    "tensorflow",
    "streamlit"
]


print("Individual categories:")

for skill in skills:

    print(
        f"{skill} -> "
        f"{get_skill_category(skill)}"
    )


print("\nGrouped categories:")

result = categorize_skills(skills)

for category, category_skills in result.items():

    print(
        f"{category}: "
        f"{category_skills}"
    )