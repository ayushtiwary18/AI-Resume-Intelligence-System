from types import SimpleNamespace
from unittest.mock import patch, MagicMock

import pytest

from resume_parser.extractor import extract_text


def test_extract_text_from_multiple_pages(tmp_path):
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"dummy pdf content")

    mock_pdf = MagicMock()
    mock_pdf.pages = [
        SimpleNamespace(extract_text=lambda: "First page text"),
        SimpleNamespace(extract_text=lambda: "Second page text"),
    ]

    with patch("resume_parser.extractor.pdfplumber.open") as mock_open:
        mock_open.return_value.__enter__.return_value = mock_pdf

        result = extract_text(str(pdf_file))

    assert result == "First page text\nSecond page text"


def test_extract_text_with_no_readable_text(tmp_path):
    pdf_file = tmp_path / "empty_text.pdf"
    pdf_file.write_bytes(b"dummy pdf content")

    mock_pdf = MagicMock()
    mock_pdf.pages = [
        SimpleNamespace(extract_text=lambda: None),
        SimpleNamespace(extract_text=lambda: "   "),
    ]

    with patch("resume_parser.extractor.pdfplumber.open") as mock_open:
        mock_open.return_value.__enter__.return_value = mock_pdf

        result = extract_text(str(pdf_file))

    assert result == ""


def test_missing_pdf_raises_error(tmp_path):
    missing_file = tmp_path / "missing.pdf"

    with pytest.raises(FileNotFoundError):
        extract_text(str(missing_file))


def test_directory_path_raises_error(tmp_path):
    with pytest.raises(ValueError, match="not a file"):
        extract_text(str(tmp_path))


def test_corrupt_pdf_raises_runtime_error(tmp_path):
    pdf_file = tmp_path / "corrupt.pdf"
    pdf_file.write_bytes(b"dummy pdf content")

    with patch(
        "resume_parser.extractor.pdfplumber.open",
        side_effect=Exception("Invalid PDF"),
    ):
        with pytest.raises(RuntimeError, match="Unable to process PDF"):
            extract_text(str(pdf_file))
