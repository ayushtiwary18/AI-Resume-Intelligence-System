import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from ui.components import build_skill_chips_html


class TestUIComponents(unittest.TestCase):
    def test_build_skill_chips_html_escapes_and_styles(self):
        html_out = build_skill_chips_html(["python", "<script>alert(1)</script>"], variant="matched")

        self.assertIn("chip-matched", html_out)
        self.assertIn("Python", html_out)
        self.assertNotIn("<script>", html_out)
        self.assertIn("&lt;Script&gt;", html_out)

    def test_build_skill_chips_html_empty_returns_empty_string(self):
        self.assertEqual(build_skill_chips_html([]), "")

    def test_home_page_shows_get_started_and_no_extra_login_button(self):
        at = AppTest.from_file("app.py")
        at.run(timeout=15)

        self.assertFalse(at.exception)
        button_labels = [btn.label for btn in at.button]
        self.assertIn("Get Started Free", button_labels)
        # Only one Log In button (in the navbar)
        self.assertEqual(button_labels.count("Log In"), 1)

    def test_ats_page_shows_options_and_pops_login_on_analyze_click(self):
        at = AppTest.from_file("app.py")
        at.session_state["nav_page"] = "ats"
        at.run(timeout=15)

        self.assertFalse(at.exception)
        self.assertEqual(len(at.info), 0)
        analyze_btn = next(
            b for b in at.button if b.label == "Analyze Resume Against Job Description"
        )
        analyze_btn.click().run(timeout=15)

        self.assertFalse(at.exception)
        self.assertTrue(any("log in" in info.value.lower() for info in at.info))

    def test_coach_page_shows_options_and_pops_login_on_action_click(self):
        at = AppTest.from_file("app.py")
        at.session_state["nav_page"] = "coach"
        at.run(timeout=15)

        self.assertFalse(at.exception)
        self.assertEqual(len(at.info), 0)
        coach_btn = next(
            b for b in at.button if b.label == "Analyze & Generate Improvement Plan"
        )
        coach_btn.click().run(timeout=15)

        self.assertFalse(at.exception)
        self.assertTrue(any("log in" in info.value.lower() for info in at.info))

    def test_authenticated_ats_page_renders_cleanly(self):
        with patch("database.operations.get_all_resumes", return_value=[]):
            at = AppTest.from_file("app.py")
            at.session_state["auth_user"] = {
                "user_id": 1,
                "name": "Test User",
                "email": "test@example.com",
            }
            at.session_state["nav_page"] = "ats"
            at.run(timeout=15)

        self.assertFalse(at.exception)

    def test_interview_prep_page_shows_preview_and_pops_login_on_click(self):
        at = AppTest.from_file("pages/2_Interview_Prep.py")
        at.run(timeout=15)

        self.assertFalse(at.exception)
        self.assertEqual(len(at.info), 0)
        gen_btn = next(
            b for b in at.button if b.label == "Generate Interview Prep Questions"
        )
        gen_btn.click().run(timeout=15)

        self.assertFalse(at.exception)
        self.assertTrue(any("log in" in info.value.lower() for info in at.info))

    def test_interview_prep_page_authenticated_renders_cleanly(self):
        with patch("database.operations.get_all_resumes", return_value=[]):
            at = AppTest.from_file("pages/2_Interview_Prep.py")
            at.session_state["auth_user"] = {
                "user_id": 1,
                "name": "Test User",
                "email": "test@example.com",
            }
            at.run(timeout=15)

        self.assertFalse(at.exception)


if __name__ == "__main__":
    unittest.main()
