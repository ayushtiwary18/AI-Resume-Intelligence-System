import re


def extract_email(text):

    if not text:
        return None

    pattern = r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
    match = re.search(pattern, text)

    return match.group() if match else None


def extract_phone(text):

    if not text:
        return None

    pattern = r'(?<!\w)(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{4}(?!\w)'

    matches = re.findall(pattern, text)

    for phone in matches:
        digits = re.sub(r'\D', '', phone)

        if 10 <= len(digits) <= 15:
            return phone.strip()

    return None


def extract_name(text):

    if not text:
        return None

    lines = text.split("\n")

    excluded_words = {
        "resume",
        "curriculum vitae",
        "profile",
        "summary",
        "objective",
        "education",
        "experience",
        "skills",
        "projects",
        "python developer",
        "data scientist",
        "software developer",
    }

    for line in lines[:10]:

        line = line.strip()

        if not line:
            continue

        if "@" in line or re.search(r"\d", line):
            continue

        if line.lower() in excluded_words:
            continue

        words = line.split()

        if 2 <= len(words) <= 4:
            if all(
                re.fullmatch(r"[A-Za-z]+\.?", word)
                for word in words
            ):
                return line

    return None
