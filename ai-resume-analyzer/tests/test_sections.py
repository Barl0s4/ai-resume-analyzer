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


def test_empty_text_yields_no_sections() -> None:
    assert split_sections("") == []
