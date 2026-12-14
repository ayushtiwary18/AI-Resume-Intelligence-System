from resume_parser.education_extractor import extract_education


def test_extracts_common_degrees():
    result = extract_education(
        "Bachelor of Technology and Master of Science"
    )
    assert "bachelor of technology" in result
    assert "master of science" in result


def test_extracts_degree_abbreviations():
    result = extract_education("B.Tech, MCA and MBA")
    assert "b.tech" in result
    assert "mca" in result
    assert "mba" in result


def test_does_not_match_degree_inside_unrelated_word():
    result = extract_education("The candidate has basic technical knowledge.")
    assert "b.tech" not in result


def test_empty_text_returns_empty_list():
    assert extract_education("") == []
