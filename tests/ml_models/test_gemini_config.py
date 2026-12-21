import unittest
from unittest.mock import MagicMock, patch
import tempfile
from pathlib import Path

from ml_models.gemini_config import (
    generate_gemini_text,
    get_gemini_api_key,
    load_env_file,
)


class TestGeminiConfig(unittest.TestCase):
    def test_load_env_file_reads_key_and_strips_quotes(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                '# comment\nGEMINI_API_KEY="my-secret-key"\n',
                encoding="utf-8",
            )

            with patch.dict("os.environ", {}, clear=True):
                loaded = load_env_file(env_path)
                key = get_gemini_api_key(env_path=env_path)

            self.assertTrue(loaded)
            self.assertEqual(key, "my-secret-key")

    def test_placeholder_key_triggers_deterministic_fallback(self):
        result = generate_gemini_text(
            "Hello",
            api_key="your_gemini_api_key_here",
        )

        self.assertEqual(result["source"], "deterministic")
        self.assertIsNone(result["ai_text"])

    def test_generate_gemini_text_success_with_mocked_sdk(self):
        mock_response = MagicMock()
        mock_response.text = "OK"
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
            result = generate_gemini_text("Say OK", api_key="AQ.FakeKey123")

        self.assertEqual(result["source"], "gemini")
        self.assertEqual(result["ai_text"], "OK")
        self.assertIsNone(result["error"])
        mock_genai.Client.assert_called_once_with(api_key="AQ.FakeKey123")

    def test_generate_gemini_text_falls_back_to_secondary_model_on_503(self):
        mock_response = MagicMock()
        mock_response.text = "Fallback model succeeded"
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            RuntimeError("503 UNAVAILABLE. high demand"),
            mock_response,
        ]
        mock_genai = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_google = MagicMock()
        mock_google.genai = mock_genai

        with patch.dict(
            "sys.modules",
            {"google": mock_google, "google.genai": mock_genai},
        ), patch("ml_models.gemini_config.time.sleep"):
            result = generate_gemini_text("Hello", api_key="AQ.FakeKey123")

        self.assertEqual(result["source"], "gemini")
        self.assertEqual(result["ai_text"], "Fallback model succeeded")
        self.assertEqual(mock_client.models.generate_content.call_count, 2)

    def test_network_error_returns_friendly_internet_message(self):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = RuntimeError(
            "[Errno 11001] getaddrinfo failed"
        )
        mock_genai = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_google = MagicMock()
        mock_google.genai = mock_genai

        with patch.dict(
            "sys.modules",
            {"google": mock_google, "google.genai": mock_genai},
        ):
            result = generate_gemini_text("Hello", api_key="AQ.FakeKey123")

        self.assertEqual(result["source"], "deterministic")
        self.assertIn("internet connection", result["error"].lower())

    def test_persistent_503_returns_friendly_high_demand_message(self):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = RuntimeError(
            "503 UNAVAILABLE. high demand"
        )
        mock_genai = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_google = MagicMock()
        mock_google.genai = mock_genai

        with patch.dict(
            "sys.modules",
            {"google": mock_google, "google.genai": mock_genai},
        ), patch("ml_models.gemini_config.time.sleep"):
            result = generate_gemini_text("Hello", api_key="AQ.FakeKey123")

        self.assertEqual(result["source"], "deterministic")
        self.assertIn("high demand", result["error"].lower())
        self.assertNotIn("{'error'", result["error"])


if __name__ == "__main__":
    unittest.main()
