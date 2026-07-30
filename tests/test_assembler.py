"""Tests for EPUB assembly."""

from __future__ import annotations

from pathlib import Path

import ebooklib
import fitz
import pytest
from ebooklib import epub

from pindle.assembler import build_epub, populate_content
from pindle.model import BookMetadata, BoundingBox, Box, BoxType
from pindle.rendering import render_pdf
from pindle.storage import ProjectStore

LETTER_W, LETTER_H = 612, 792


@pytest.fixture
def labelled_project(tmp_path: Path):
    """Render a 1-page PDF and hand-label a heading, a prose block, and a figure."""
    doc = fitz.open()
    page = doc.new_page(width=LETTER_W, height=LETTER_H)
    page.insert_text((72, 90), "Chapter One", fontsize=22)
    page.insert_textbox(
        fitz.Rect(72, 120, 540, 220),
        "Neural networks learn by adjusting weights through backpropagation.",
        fontsize=12,
    )
    page.draw_rect(fitz.Rect(160, 320, 452, 470), color=(0, 0, 0), width=1.5)
    pdf_path = tmp_path / "sample.pdf"
    doc.save(pdf_path)
    doc.close()

    store = ProjectStore(tmp_path / "proj")
    project = render_pdf(pdf_path, store, dpi=150, metadata=BookMetadata(title="My Book"),
                         labeler="Steven")
    project.pages[0].boxes = [
        Box(bbox=BoundingBox(x0=0.05, y0=0.05, x1=0.90, y1=0.13), type=BoxType.HEADING, order=1),
        Box(bbox=BoundingBox(x0=0.10, y0=0.14, x1=0.90, y1=0.29), type=BoxType.PROSE, order=2),
        Box(bbox=BoundingBox(x0=0.25, y0=0.39, x1=0.75, y1=0.60), type=BoxType.FIGURE, order=3),
    ]

    open_doc = fitz.open(pdf_path)
    populate_content(open_doc, store, project)
    open_doc.close()
    return project, store, pdf_path


def test_populate_fills_text_and_image(labelled_project) -> None:
    project, store, _ = labelled_project
    boxes = project.pages[0].boxes
    assert "Chapter One" in (boxes[0].content.text or "")
    assert "backpropagation" in (boxes[1].content.text or "")
    assert boxes[2].content.image_path is not None
    assert store.resolve(boxes[2].content.image_path).exists()


def test_build_epub_writes_a_file(labelled_project, tmp_path: Path) -> None:
    project, store, _ = labelled_project
    out = build_epub(project, store, tmp_path / "book.epub")
    assert out.exists()
    assert out.stat().st_size > 0


def test_epub_is_valid_and_has_expected_content(labelled_project, tmp_path: Path) -> None:
    project, store, _ = labelled_project
    out = build_epub(project, store, tmp_path / "book.epub")

    book = epub.read_epub(str(out))
    assert book.title == "My Book"

    docs = list(book.get_items_of_type(ebooklib.ITEM_DOCUMENT))
    combined = " ".join(d.get_content().decode("utf-8") for d in docs)
    assert "Chapter One" in combined
    assert "backpropagation" in combined

    images = list(book.get_items_of_type(ebooklib.ITEM_IMAGE))
    assert len(images) >= 1  # the figure crop got embedded


def test_heading_starts_a_chapter(labelled_project, tmp_path: Path) -> None:
    project, store, _ = labelled_project
    out = build_epub(project, store, tmp_path / "book.epub")
    book = epub.read_epub(str(out))
    titles = [c.title for c in book.toc]
    assert "Chapter One" in titles