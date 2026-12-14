from ats.semantic_matcher import calculate_semantic_similarity
from ml_models.semantic_model import calculate_ml_similarity


job_description = """
Develop machine learning models for predictive analytics.
Clean datasets, perform exploratory data analysis,
and build data-driven solutions using Python and SQL.
"""


test_cases = {
    "Direct Match": """
    Developed machine learning models for predictive analytics.
    Performed data cleaning and exploratory data analysis.
    Used Python and SQL.
    """,

    "Semantic Match": """
    Created predictive systems from historical business data.
    Prepared raw datasets, identified patterns,
    and implemented analytical solutions using programming tools.
    """,

    "Keyword Trap": """
    Python SQL machine learning predictive analytics.
    Worked in customer support, sales administration,
    and office operations without developing analytical models.
    """
}


for case_name, resume_text in test_cases.items():

    tfidf = calculate_semantic_similarity(
        resume_text,
        job_description
    )

    ml_score = calculate_ml_similarity(
        resume_text,
        job_description
    )

    print(f"\n{case_name}")
    print(f"TF-IDF: {tfidf}%")
    print(f"MiniLM: {ml_score}%")