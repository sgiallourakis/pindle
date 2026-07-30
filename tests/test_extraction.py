"""Tests for text extraction.

We build a PDF with text at known positions, then check that a box over a given
region extracts that region's text and nothing else — which also proves the
normalized-to-point projection lands where we expect.
"""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from pindle.extraction import extract_text
from pindle.model import BoundingBox, Box, BoxType, Page

LETTER_W, LETTER_H = 612, 792


@pytest.fixture
def text_pdf(tmp_path: Path) -> Path:
    """A 1-page US-Letter PDF: 'HELLO WORLD' near the top, 'BOTTOM TEXT' near
    the bottom, and nothing in the middle."""
    doc = fitz.open()
    page = doc.new_page(width=LETTER_W, height=LETTER_H)
    page.insert_text((72, 100), "HELLO WORLD", fontsize=20)   # top
    page.insert_text((72, 700), "BOTTOM TEXT", fontsize=20)   # bottom
    path = tmp_path / "text.pdf"
    doc.save(path)
    doc.close()
    return path


def _page() -> Page:
    # Pixel dims are required by the model but unused by extraction (it reads
    # point dims from the PDF); any valid values are fine.
    return Page(index=0, width_px=1275, height_px=1650, dpi=150)


def _box(x0: float, y0: float, x1: float, y1: float) -> Box:
    return Box(bbox=BoundingBox(x0=x0, y0=y0, x1=x1, y1=y1), type=BoxType.PROSE, order=1)


def test_extracts_text_from_a_region(text_pdf: Path) -> None:
    doc = fitz.open(text_pdf)
    top = _box(0.05, 0.05, 0.95, 0.25)          # covers the top line only
    assert "HELLO WORLD" in extract_text(doc, _page(), top)
    doc.close()


def test_region_excludes_other_regions(text_pdf: Path) -> None:
    doc = fitz.open(text_pdf)
    top = _box(0.05, 0.05, 0.95, 0.25)
    result = extract_text(doc, _page(), top)
    assert "HELLO" in result
    assert "BOTTOM" not in result               # the bottom line is outside the box
    doc.close()


def test_bottom_region_extracts_bottom_text(text_pdf: Path) -> None:
    doc = fitz.open(text_pdf)
    bottom = _box(0.05, 0.80, 0.95, 0.95)
    result = extract_text(doc, _page(), bottom)
    assert "BOTTOM TEXT" in result
    assert "HELLO" not in result
    doc.close()


def test_empty_region_returns_empty_string(text_pdf: Path) -> None:
    """A region with no text (the middle of the page) yields "" — the signal for
    'no text layer here, fall back to an image', not an error."""
    doc = fitz.open(text_pdf)
    middle = _box(0.40, 0.45, 0.60, 0.55)
    assert extract_text(doc, _page(), middle) == ""
    doc.close()


def test_full_page_box_gets_all_text(text_pdf: Path) -> None:
    doc = fitz.open(text_pdf)
    whole = _box(0.0, 0.0, 1.0, 1.0)
    result = extract_text(doc, _page(), whole)
    assert "HELLO WORLD" in result
    assert "BOTTOM TEXT" in result
    doc.close()