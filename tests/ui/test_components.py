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

    def test_main_app_login_gate_renders_cleanly(self):
        with patch("database.auth.count_unassigned_resumes", return_value=0):
            at = AppTest.from_file("app.py")
            at.run(timeout=15)

        self.assertFalse(at.exception)

    def test_main_app_authenticated_renders_cleanly(self):
        with patch("database.operations.get_all_resumes", return_value=[]):
            at = AppTest.from_file("app.py")
            at.session_state["auth_user"] = {
                "user_id": 1,
                "name": "Test User",
                "email": "test@example.com",
            }
            at.run(timeout=15)

        self.assertFalse(at.exception)

    def test_interview_prep_page_renders_cleanly_in_guest_mode(self):
        with patch("database.operations.get_all_resumes", return_value=[]):
            at = AppTest.from_file("pages/2_Interview_Prep.py")
            at.session_state["is_guest"] = True
            at.run(timeout=15)

        self.assertFalse(at.exception)

    def test_interview_prep_page_login_gate_renders_cleanly(self):
        with patch("database.auth.count_unassigned_resumes", return_value=0):
            at = AppTest.from_file("pages/2_Interview_Prep.py")
            at.run(timeout=15)

        self.assertFalse(at.exception)


if __name__ == "__main__":
    unittest.main()
