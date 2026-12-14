import unittest
from unittest.mock import MagicMock, patch

from interview_prep.question_generator import (
    evaluate_practice_answer,
    evaluate_practice_answer_with_ai,
    generate_ai_interview_prep,
    generate_interview_prep,
)


class TestInterviewQuestionGenerator(unittest.TestCase):
    def test_generates_technical_gap_deep_dive_and_behavioral_questions(self):
        resume_text = (
            "Jane Doe\n"
            "Experience\n"
            "Developed predictive churn models using Python and Scikit-learn on 50,000+ records, improving recall by 18%.\n"
            "Education\n"
            "B.Tech Computer Science"
        )
        profile = {
            "skills": ["python", "sql", "scikit-learn"],
            "education": ["b.tech"],
            "experience": ["2+ Years"],
        }
        jd = "Looking for a Data Scientist experienced in Python, SQL, TensorFlow, and Docker."

        prep = generate_interview_prep(
            resume_text=resume_text,
            candidate_profile=profile,
            job_description=jd,
            role_title="Data Scientist",
        )

        self.assertEqual(prep["focus_skills"], ["python", "sql"])
        self.assertEqual(prep["gap_skills"], ["docker", "tensorflow"])
        self.assertTrue(prep["technical_questions"])
        self.assertEqual(len(prep["gap_questions"]), 2)
        self.assertTrue(prep["resume_deep_dive"])
        self.assertTrue(prep["behavioral_questions"])

    def test_works_without_job_description(self):
        prep = generate_interview_prep(
            resume_text="Built a Flask REST API with PostgreSQL.",
            candidate_profile={"skills": ["python", "flask", "postgresql"]},
        )

        self.assertEqual(prep["gap_questions"], [])
        self.assertEqual(len(prep["technical_questions"]), 3)
        self.assertTrue(prep["behavioral_questions"])

    def test_evaluate_practice_answer_scores_empty_vs_detailed_response(self):
        empty = evaluate_practice_answer("Explain SQL indexing.", "")
        detailed = evaluate_practice_answer(
            "Explain SQL indexing.",
            (
                "In a customer analytics project, I optimized a slow query using EXPLAIN plans "
                "and added a composite index while replacing SELECT * with specific columns. "
                "We also used ROW_NUMBER() window functions instead of correlated subqueries, "
                "which reduced report latency by 65% across 2 million rows."
            ),
            expected_points=[
                "Explain indexing, EXPLAIN plans, and avoiding SELECT *",
                "Contrast ROW_NUMBER() with GROUP BY aggregations",
            ],
        )

        self.assertEqual(empty["score"], 0)
        self.assertGreater(detailed["score"], 75)

    def test_ai_interview_prep_falls_back_without_key(self):
        with patch.dict("os.environ", {}, clear=True), patch(
            "ml_models.gemini_config.load_env_file",
            return_value=False,
        ):
            result = generate_ai_interview_prep("Python resume", api_key="")

        self.assertEqual(result["source"], "deterministic")
        self.assertIsNone(result["ai_text"])

    def test_ai_interview_prep_uses_gemini_when_key_given(self):
        mock_response = MagicMock()
        mock_response.text = "## 1. Role-Specific Technical Questions\n- Explain GIL."
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_genai = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_google = MagicMock()
        mock_google.genai = mock_genai

        with patch.dict(
            "sys.modules",
            {"google": mock_google, "google.genai": mock_genai},
        ):
            result = generate_ai_interview_prep(
                "Python resume",
                job_description="Python Engineer",
                api_key="test-key",
            )

        self.assertEqual(result["source"], "gemini")
        self.assertIn("Explain GIL", result["ai_text"])

    def test_evaluate_practice_answer_with_ai_falls_back_when_empty(self):
        result = evaluate_practice_answer_with_ai("Explain SQL.", "")
        self.assertEqual(result["source"], "deterministic")
        self.assertIsNone(result["ai_text"])

    def test_evaluate_practice_answer_with_ai_uses_gemini_when_key_given(self):
        mock_response = MagicMock()
        mock_response.text = "**What Worked Well**\nClear indexing explanation."
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_genai = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_google = MagicMock()
        mock_google.genai = mock_genai

        with patch.dict(
            "sys.modules",
            {"google": mock_google, "google.genai": mock_genai},
        ):
            result = evaluate_practice_answer_with_ai(
                "Explain SQL indexing.",
                "I used EXPLAIN and composite indexes.",
                expected_points=["Use EXPLAIN"],
                api_key="test-key",
            )

        self.assertEqual(result["source"], "gemini")
        self.assertIn("What Worked Well", result["ai_text"])


if __name__ == "__main__":
    unittest.main()
