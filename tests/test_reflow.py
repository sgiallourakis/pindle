"""Tests for text reflow."""

from __future__ import annotations

from pindle.reflow import reflow_text


def test_joins_wrapped_lines_with_a_space() -> None:
    raw = "Neural networks learn by\nadjusting weights over time."
    assert reflow_text(raw) == "Neural networks learn by adjusting weights over time."


def test_dehyphenates_words_split_across_lines() -> None:
    raw = "a process called back-\npropagation minimizes error."
    assert reflow_text(raw) == "a process called backpropagation minimizes error."


def test_preserves_paragraph_breaks() -> None:
    raw = "First paragraph here.\n\nSecond paragraph here."
    assert reflow_text(raw) == "First paragraph here.\n\nSecond paragraph here."


def test_blank_line_with_whitespace_still_splits() -> None:
    raw = "Para one.\n   \nPara two."
    assert reflow_text(raw) == "Para one.\n\nPara two."


def test_collapses_multiple_spaces() -> None:
    assert reflow_text("too    many     spaces") == "too many spaces"


def test_mid_line_hyphens_are_preserved() -> None:
    # A real compound-word hyphen is not at a line seam, so it survives.
    raw = "this is a well-known result\nin the field."
    assert reflow_text(raw) == "this is a well-known result in the field."


def test_multiline_paragraph_joins_into_one() -> None:
    raw = "line one\nline two\nline three"
    assert reflow_text(raw) == "line one line two line three"


def test_empty_string_returns_empty() -> None:
    assert reflow_text("") == ""


def test_strips_leading_and_trailing_whitespace() -> None:
    assert reflow_text("  padded text  ") == "padded text"