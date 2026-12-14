from resume_parser.info_extractor import (
    extract_email,
    extract_phone,
    extract_name,
)


def test_extracts_email():
    assert extract_email("Contact: user@example.com") == "user@example.com"


def test_email_returns_none_when_missing():
    assert extract_email("No contact details available") is None


def test_extracts_indian_phone():
    assert extract_phone("Phone: +91 9876543210") == "+91 9876543210"


def test_extracts_international_phone():
    assert extract_phone("Phone: +1 202 555 0123") == "+1 202 555 0123"


def test_extracts_name_with_initial():
    assert extract_name("A. Kumar Tiwary\nuser@example.com") == "A. Kumar Tiwary"


def test_does_not_treat_resume_heading_as_name():
    assert extract_name("Resume\nSummary\nPython developer") is None
