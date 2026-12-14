import unittest
from unittest.mock import MagicMock, patch

from ats.resume_improver import (
    audit_resume_structure,
    build_suggested_summary,
    generate_ai_resume_suggestions,
    generate_improvement_plan,
)


class TestResumeImprover(unittest.TestCase):
    def test_empty_resume_returns_zero_readiness(self):
        result = audit_resume_structure("", {})

        self.assertEqual(result["readiness_score"], 0)
        self.assertEqual(result["word_count"], 0)
        self.assertTrue(any(s["priority"] == "High" for s in result["suggestions"]))

    def test_well_structured_resume_scores_higher_than_weak_resume(self):
        weak_resume = "Responsible for Python tasks. Worked on SQL."
        weak_profile = {
            "name": None,
            "email": None,
            "phone": None,
            "skills": ["python", "sql"],
            "education": [],
            "experience": [],
        }

        strong_resume = (
            "Jane Doe\n"
            "jane@example.com | +1 555 234 5678\n"
            "Professional Summary\n"
            "Data Scientist with 3+ years of experience building scalable ML models.\n"
            "Technical Skills\n"
            "Python, SQL, Pandas, Scikit-learn, TensorFlow, Power BI\n"
            "Work Experience\n"
            "Developed predictive churn models on 100,000+ records, improving retention by 18%.\n"
            "Automated ETL pipelines and optimized SQL queries, reducing runtime by 40%.\n"
            "Projects\n"
            "Built an NLP classifier serving 5,000+ users.\n"
            "Education\n"
            "B.Tech in Computer Science\n"
            + (" Additional project details covering model evaluation and deployment." * 15)
        )
        strong_profile = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+1 555 234 5678",
            "skills": ["python", "sql", "pandas", "scikit-learn", "tensorflow", "power bi"],
            "education": ["b.tech"],
            "experience": ["3+ Years"],
        }

        weak_audit = audit_resume_structure(weak_resume, weak_profile)
        strong_audit = audit_resume_structure(strong_resume, strong_profile)

        self.assertGreater(strong_audit["readiness_score"], weak_audit["readiness_score"])
        self.assertGreaterEqual(strong_audit["metrics_count"], 2)
        self.assertIn("responsible for", weak_audit["weak_phrases"])
        self.assertIn("worked on", weak_audit["weak_phrases"])

    def test_improvement_plan_prioritizes_high_importance_missing_skills(self):
        plan = generate_improvement_plan(
            resume_text="Skills\nPython, SQL\nExperience\nBuilt dashboards.",
            candidate_profile={"skills": ["python", "sql"], "education": ["b.tech"], "experience": []},
            job_description="Looking for TensorFlow and Docker.",
            ats_score=45.0,
            matched_skills=["python", "sql"],
            missing_skills=["tensorflow", "docker"],
            skill_importance={
                "tensorflow": {"count": 3, "importance": "High"},
                "docker": {"count": 1, "importance": "Normal"},
            },
            semantic_similarity=48.0,
        )

        categories = [item["category"] for item in plan["suggestions"]]
        issues_text = " ".join(item["issue"].lower() for item in plan["suggestions"])

        self.assertIn("JD Skill Alignment", categories)
        self.assertIn("ATS Keyword Visibility", categories)
        self.assertIn("tensorflow", issues_text)
        self.assertIn("Python", plan["suggested_summary"])

    def test_context_alignment_warning_when_ats_high_but_semantic_low(self):
        plan = generate_improvement_plan(
            resume_text="Skills\nPython SQL Pandas",
            candidate_profile={"skills": ["python", "sql", "pandas"]},
            job_description="Data Science role requiring Python, SQL, Pandas.",
            ats_score=85.0,
            matched_skills=["python", "sql", "pandas"],
            missing_skills=[],
            semantic_similarity=20.0,
        )

        categories = [item["category"] for item in plan["suggestions"]]
        self.assertIn("Context Alignment", categories)

    def test_suggested_summary_includes_skills_and_gaps(self):
        summary = build_suggested_summary(
            {"skills": ["python", "sql"], "education": ["b.tech"], "experience": ["2+ Years"]},
            matched_skills=["python", "sql"],
            missing_skills=["tensorflow"],
        )

        self.assertIn("2+ Years", summary)
        self.assertIn("Python", summary)
        self.assertIn("Tensorflow", summary)

    def test_ai_suggestions_fall_back_when_no_api_key(self):
        with patch.dict("os.environ", {}, clear=True), patch(
            "ml_models.gemini_config.load_env_file",
            return_value=False,
        ):
            result = generate_ai_resume_suggestions(
                resume_text="Python developer",
                api_key="",
            )

        self.assertEqual(result["source"], "deterministic")
        self.assertIsNone(result["ai_text"])
        self.assertIn("GEMINI_API_KEY", result["error"])

    def test_ai_suggestions_return_gemini_response_when_key_valid(self):
        mock_response = MagicMock()
        mock_response.text = "## Suggested Professional Summary\nStrong Python engineer."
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
            result = generate_ai_resume_suggestions(
                resume_text="Python developer",
                job_description="Need Python",
                matched_skills=["python"],
                missing_skills=["sql"],
                audit_result={"missing_sections": ["Summary / Objective"]},
                api_key="fake-test-key",
            )

        self.assertEqual(result["source"], "gemini")
        self.assertIn("Suggested Professional Summary", result["ai_text"])
        self.assertIsNone(result["error"])
        mock_genai.Client.assert_called_once_with(api_key="fake-test-key")


if __name__ == "__main__":
    unittest.main()
