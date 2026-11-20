from resume_parser.skill_extractor import extract_skills


def test_extracts_exact_skill_names():
    result = extract_skills("Experienced in Python, Java and SQL.")
    assert result == ["python", "java", "sql"]


def test_java_does_not_match_javascript():
    result = extract_skills("Experienced in JavaScript development.")
    assert "java" not in result
    assert "javascript" in result


def test_sql_does_not_match_nosql():
    result = extract_skills("Experienced in NoSQL databases.")
    assert "sql" not in result


def test_extracts_vue_js():
    result = extract_skills("Frontend development using Vue.js.")
    assert "vue.js" in result


def test_extracts_programming_language_symbols():
    result = extract_skills("Experience with C++ and C#.")
    assert "c++" in result
    assert "c#" in result


def test_duplicate_skills_are_returned_once():
    result = extract_skills("Python, Python and advanced Python.")
    assert result.count("python") == 1


def test_empty_text_returns_empty_list():
    assert extract_skills("") == []
