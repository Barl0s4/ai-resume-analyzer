"""Unit tests for resume section boundary detection."""

from app.ml.nlp.sections import match_heading, split_sections

SAMPLE = """\
Jane Doe
jane@example.com | 555-0100

Summary
Backend engineer with 5 years of experience building APIs.

WORK EXPERIENCE
Acme Corp - Senior Engineer

Education
B.S. Computer Science

TECHNICAL SKILLS:
Python, FastAPI, PostgreSQL"""


def test_splits_into_expected_sections() -> None:
    sections = split_sections(SAMPLE)
    assert [s.name for s in sections] == [
        "header",
        "summary",
        "experience",
        "education",
        "skills",
    ]


def test_header_holds_contact_details() -> None:
    header = split_sections(SAMPLE)[0]
    assert "Jane Doe" in header.content
    assert "jane@example.com" in header.content


def test_section_content_excludes_heading_line() -> None:
    skills = split_sections(SAMPLE)[-1]
    assert skills.content == "Python, FastAPI, PostgreSQL"


def test_heading_variants_match() -> None:
    assert match_heading("EDUCATION") == "education"
    assert match_heading("  Work History:  ") == "experience"
    assert match_heading("3. Projects") == "projects"


def test_prose_mentioning_keywords_is_not_a_heading() -> None:
    assert match_heading("5 years of experience building APIs.") is None
    assert match_heading("Improved my skills at Acme") is None


def test_resume_without_headings_becomes_single_header_section() -> None:
    text = "Jane Doe\nSome unconventional free-form resume text."
    sections = split_sections(text)
    assert [s.name for s in sections] == ["header"]
    assert "unconventional" in sections[0].content


def test_duplicate_headings_yield_two_sections() -> None:
    text = "Experience\nAcme Corp\n\nExperience\nGlobex Inc"
    names = [s.name for s in split_sections(text)]
    assert names == ["experience", "experience"]


def test_adjacent_headings_keep_the_empty_section() -> None:
    text = "Skills\nEducation\nB.S. Computer Science"
    sections = split_sections(text)
    assert [s.name for s in sections] == ["skills", "education"]
    assert sections[0].content == ""


def test_trailing_heading_is_not_dropped() -> None:
    sections = split_sections("Summary\nAn engineer.\nPublications")
    assert [s.name for s in sections] == ["summary", "publications"]
    assert sections[-1].content == ""


def test_languages_label_inside_skills_block_stays_content() -> None:
    text = "Skills\nLanguages\nPython, Java\nFrameworks\nFastAPI, Django"
    sections = split_sections(text)
    assert [s.name for s in sections] == ["skills"]
    assert "Languages" in sections[0].content


def test_languages_after_paragraph_break_is_a_heading() -> None:
    text = "Skills\nPython, Java\n\nLanguages\nEnglish, Spanish"
    assert [s.name for s in split_sections(text)] == ["skills", "languages"]


def test_overlong_line_is_never_a_heading() -> None:
    assert match_heading("experience " * 8) is None


def test_empty_text_yields_no_sections() -> None:
    assert split_sections("") == []
