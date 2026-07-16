"""Unit tests for the text cleaning service."""

from app.backend.services.cleaner import clean_text


def test_normalizes_unicode_ligatures_and_nbsp() -> None:
    assert clean_text("eﬃcient team") == "efficient team"


def test_normalizes_bullets_to_hyphens() -> None:
    assert clean_text("• Python\n● SQL") == "- Python\n- SQL"


def test_strips_control_chars() -> None:
    assert clean_text("Hello\x00\x0cworld") == "Helloworld"


def test_unifies_newlines_and_collapses_blank_runs() -> None:
    assert clean_text("a\r\nb\r c\n\n\n\nd") == "a\nb\nc\n\nd"


def test_collapses_internal_spacing_and_trims() -> None:
    assert clean_text("  Python,   SQL\t\tDocker  ") == "Python, SQL Docker"


def test_strips_zero_width_characters() -> None:
    assert clean_text("Py​th‍on⁠!") == "Python!"


def test_strips_soft_hyphens_and_bom() -> None:
    assert clean_text("﻿data­base") == "database"


def test_normalizes_fullwidth_forms() -> None:
    assert clean_text("ＦａｓｔＡＰＩ") == "FastAPI"


def test_preserves_accented_names() -> None:
    assert clean_text("José García") == "José García"


def test_empty_input_stays_empty() -> None:
    assert clean_text("") == ""
