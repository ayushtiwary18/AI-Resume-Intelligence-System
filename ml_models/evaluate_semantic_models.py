from pathlib import Path

from resume_parser.extractor import extract_text
from resume_parser.info_extractor import extract_name
from ats.semantic_matcher import calculate_semantic_similarity
from ml_models.semantic_model import calculate_ml_similarity


BASE_DIR = Path(__file__).resolve().parent.parent
RESUME_DIR = BASE_DIR / "uploads" / "resumes"

JOB_DESCRIPTION = """
Job Title: Junior Data Scientist

We are looking for a motivated Junior Data Scientist to join our
data analytics and machine learning team.

Responsibilities:
- Analyze large datasets to identify trends and business insights.
- Build and evaluate machine learning models.
- Perform data cleaning, preprocessing, and exploratory data analysis.
- Develop solutions using Python and SQL.
- Work with Pandas and NumPy.
- Collaborate with engineering and business teams.
- Create dashboards using Power BI.
- Communicate technical findings clearly.

Requirements:
- Python, SQL, Pandas, NumPy.
- Machine learning algorithms and statistical concepts.
- Scikit-learn.
- Data visualization and exploratory data analysis.
- Git and GitHub.
- Analytical and problem-solving skills.

Preferred:
- TensorFlow or PyTorch.
- Deep learning and NLP.
- Real-world data science projects.
- AWS or Azure.

Education:
Bachelor's degree in Computer Science, Data Science,
Statistics, Mathematics, or a related field.
"""


def main():

    resume_files = sorted(RESUME_DIR.glob("*.pdf"))

    if not resume_files:
        print("No PDF resumes found.")
        return

    print("\n--- TF-IDF vs MiniLM Evaluation ---\n")

    for resume_file in resume_files:

        try:
            resume_text = extract_text(str(resume_file))

            if not resume_text.strip():
                print(f"Skipped: {resume_file.name} (no readable text)")
                continue

            candidate_name = extract_name(resume_text) or "Name not detected"

            tfidf_score = calculate_semantic_similarity(
                resume_text,
                JOB_DESCRIPTION
            )

            ml_score = calculate_ml_similarity(
                resume_text,
                JOB_DESCRIPTION
            )

            print(f"Resume: {resume_file.name}")
            print(f"Candidate: {candidate_name}")
            print(f"TF-IDF: {tfidf_score}%")
            print(f"MiniLM: {ml_score}%")
            print("-" * 45)

        except Exception as error:
            print(f"Error processing {resume_file.name}: {error}")


if __name__ == "__main__":
    main()