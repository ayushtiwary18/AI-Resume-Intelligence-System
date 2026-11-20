from resume_parser.experience_extractor import extract_experience


def test_extracts_years_of_experience():
    result = extract_experience("3 years of experience in Python.")
    assert "3+ Years" in result


def test_extracts_yrs_format():
    result = extract_experience("5 yrs experience in data science.")
    assert "5+ Years" in result


def test_extracts_experience_first_format():
    result = extract_experience("Experience: 4 years")
    assert "4+ Years" in result


def test_extracts_decimal_experience():
    result = extract_experience("2.5 years of experience.")
    assert "2.5+ Years" in result


def test_empty_text_returns_empty_list():
    assert extract_experience("") == []


def test_unrelated_numbers_are_not_experience():
    result = extract_experience("Graduated in 2024 with 85 percent marks.")
    assert result == []
