"""Resume section boundary detection (regex + heuristics)."""

import re
from dataclasses import dataclass

MAX_HEADING_LENGTH = 60

_SECTION_PATTERNS: tuple[tuple[str, str], ...] = (
    ("summary", r"(professional\s+)?(summary|objective|profile|about(\s+me)?)"),
    (
        "experience",
        r"((work|professional|employment|relevant)\s+)?"
        r"(experience|employment|work\s+history)",
    ),
    ("education", r"education(al\s+background)?|academics?"),
    (
        "skills",
        r"((technical|core|key)\s+)?(skills|competencies|technologies)"
        r"|tech(nology)?\s+stack",
    ),
    ("projects", r"((personal|academic|selected)\s+)?projects?"),
    ("certifications", r"certifications?|licenses?\s*(&|and)?\s*(certifications?)?"),
    ("awards", r"awards?|honou?rs?|achievements?"),
    ("publications", r"publications?"),
    ("languages", r"languages?"),
    ("volunteering", r"volunteer(ing)?(\s+experience)?|community\s+service"),
    ("interests", r"interests?|hobbies"),
)

_COMPILED: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(rf"^\s*(\d+[.)]\s*)?({pattern})\s*:?\s*$", re.IGNORECASE))
    for name, pattern in _SECTION_PATTERNS
)


@dataclass(frozen=True)
class Section:
    name: str
    content: str


# Common sub-labels inside a skills block; only treated as headings at a
# paragraph break so "Skills\nLanguages\nPython..." keeps its skills section.
_AMBIGUOUS_HEADINGS = frozenset({"languages", "interests"})


def match_heading(line: str) -> str | None:
    """Return the canonical section name if the line is a section heading."""
    stripped = line.strip()
    if not stripped or len(stripped) > MAX_HEADING_LENGTH:
        return None
    for name, pattern in _COMPILED:
        if pattern.match(stripped):
            return name
    return None


def split_sections(text: str) -> list[Section]:
    """Split cleaned resume text into sections; text before the first heading
    becomes a "header" section (name, contact details). Sections opened by an
    explicit heading are kept even when empty (adjacent headings)."""
    sections: list[Section] = []
    current_name = "header"
    opened_by_heading = False
    previous_line: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        content = "\n".join(buffer).strip()
        if content or opened_by_heading:
            sections.append(Section(name=current_name, content=content))
        buffer.clear()

    for line in text.splitlines():
        heading = match_heading(line)
        if heading in _AMBIGUOUS_HEADINGS and previous_line is not None:
            if previous_line.strip():
                heading = None
        if heading is not None:
            flush()
            current_name = heading
            opened_by_heading = True
        else:
            buffer.append(line)
        previous_line = line
    flush()
    return sections
