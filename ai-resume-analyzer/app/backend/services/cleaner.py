"""Text cleaning: unicode normalization, whitespace cleanup, section detection."""

import re
import unicodedata

from app.ml.nlp.sections import Section, split_sections

_BULLET_CHARS = "•●▪◦‣∙·"
_BULLET_TABLE = {ord(char): "-" for char in _BULLET_CHARS}
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_INVISIBLE_RE = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def normalize_unicode(text: str) -> str:
    """NFKC-normalize (ligatures, NBSP, fullwidth forms) and unify newlines."""
    normalized = unicodedata.normalize("NFKC", text)
    return normalized.replace("\r\n", "\n").replace("\r", "\n")


def normalize_bullets(text: str) -> str:
    return text.translate(_BULLET_TABLE)


def strip_control_chars(text: str) -> str:
    return _CONTROL_RE.sub("", text)


def strip_invisible_chars(text: str) -> str:
    """Drop zero-width and soft-hyphen artifacts that PDF extraction leaves
    behind (they survive NFKC and silently split tokens)."""
    return _INVISIBLE_RE.sub("", text)


def collapse_whitespace(text: str) -> str:
    lines = (_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.split("\n"))
    return _MULTI_NEWLINE_RE.sub("\n\n", "\n".join(lines)).strip()


def clean_text(raw: str) -> str:
    """Full cleaning pipeline over raw extracted PDF text."""
    text = normalize_unicode(raw)
    text = strip_invisible_chars(text)
    text = strip_control_chars(text)
    text = normalize_bullets(text)
    return collapse_whitespace(text)


def detect_sections(cleaned_text: str) -> list[Section]:
    """Detect resume sections in cleaned text (delegates to app.ml.nlp)."""
    return split_sections(cleaned_text)
