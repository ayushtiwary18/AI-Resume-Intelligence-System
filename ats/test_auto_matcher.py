import unittest

from ats.auto_matcher import evaluate_resume_without_jd, extract_resume_summary_excerpt


class TestAutoMatcher(unittest.TestCase):
    def test_extracts_summary_section_when_present(self):
        resume_text = (
            "John Doe\n"
            "Professional Summary\n"
            "Data Scientist skilled in Python, SQL, and machine learning.\n"
            "Experience\n"
            "Built forecasting pipelines."
        )
        excerpt = extract_resume_summary_excerpt(resume_text)

        self.assertIn("Data Scientist skilled in Python", excerpt)
        self.assertNotIn("Built forecasting pipelines", excerpt)

    def test_empty_resume_returns_zero_auto_ats_score(self):
        result = evaluate_resume_without_jd("", {}, include_db_jobs=False)

        self.assertEqual(result["overall_auto_ats_score"], 0.0)
        self.assertEqual(result["readiness_score"], 0)
        self.assertIsNone(result["best_match"])
        self.assertEqual(result["top_matches"], [])

    def test_auto_matches_data_scientist_resume_and_custom_jobs(self):
        resume_text = (
            "Jane Doe\njane@example.com | +1 555 123 4567\n"
            "Summary\nData Scientist with 2+ years of experience in Python, SQL, Pandas, NumPy, Scikit-learn, and Machine Learning.\n"
            "Skills\nPython, SQL, Pandas, NumPy, Scikit-learn, Machine Learning, Power BI\n"
            "Projects\nBuilt churn prediction models on 20,000+ rows improving accuracy by 15%.\n"
            "Education\nB.Tech Computer Science"
        )
        profile = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+1 555 123 4567",
            "skills": ["python", "sql", "pandas", "numpy", "scikit-learn", "machine learning", "power bi"],
            "education": ["b.tech"],
            "experience": ["2+ Years"],
        }
        custom_jobs = [
            {
                "title": "Senior Frontend Architect",
                "description": "TypeScript React CSS frontend architecture.",
                "required_skills": ["typescript", "react", "css"],
                "source": "Recruiter Job",
            }
        ]

        result = evaluate_resume_without_jd(
            resume_text=resume_text,
            candidate_profile=profile,
            custom_jobs=custom_jobs,
            include_db_jobs=False,
        )

        self.assertGreater(result["overall_auto_ats_score"], 50.0)
        self.assertIsNotNone(result["best_match"])
        self.assertEqual(result["best_match"]["title"], "Data Scientist")
        self.assertEqual(len(result["top_matches"]), 5)
        self.assertTrue(result["improvement_plan"]["suggestions"])


if __name__ == "__main__":
    unittest.main()
