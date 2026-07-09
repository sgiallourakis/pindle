"""test_rendering.py

Tests for PDF rendering and box cropping.
 
We generate a small PDF on the fly with PyMuPDF rather than committing a binary
fixture to the repo: the test is self-contained, and the PDF's exact geometry
(US Letter, 612x792 points) is known, so the expected pixel dimensions are
predictable.
"""


from __future__ import annotations
 
import hashlib
from pathlib import Path
 
import fitz
import pytest
from PIL import Image
 
from pindle.geometry import to_pixel_ints
from pindle.model import BookMetadata, BoundingBox, Box, BoxType
from pindle.rendering import crop_box, render_pdf
from pindle.storage import ProjectStore


# US Letter in PDF points (1/72 inch). At 200 DPI this is 1700x2200 px.
LETTER_W, LETTER_H = 612, 792


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    """A 2-page US-Letter PDF with a little content on each page."""
    doc = fitz.open()
    for n in range(2):
        page = doc.new_page(width=LETTER_W, height=LETTER_H)
        page.insert_text((72, 100), f"HEADING {n}", fontsize=24)
        page.draw_rect(fitz.Rect(72, 300, 300, 450), color=(0,0,0), width=2)
    path = tmp_path / "sample.pdf"
    doc.save(path)
    doc.close()
    return path


def test_render_produces_one_page_per_pdf_page(sample_pdf: Path, tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "proj")
    project = render_pdf(sample_pdf, store, dpi=200)
    assert len(project.pages) == 2
    assert [p.index for p in project.pages] == [0, 1]


def test_render_computes_expected_pixel_dimensions(sample_pdf: Path, tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "proj")
    project = render_pdf(sample_pdf, store, dpi=200)
    page = project.pages[0]
    assert (page.width_px, page.height_px) == (1700, 2200)  # 612/792 * 200/72
    assert page.dpi == 200

def test_render_writes_image_files_with_relative_paths(sample_pdf: Path, tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "proj")
    project = render_pdf(sample_pdf, store, dpi=150)
    for page in project.pages:
        assert page.image_path == store.page_image_relpath(page.index)
        assert not Path(page.image_path).is_absolute()          # portable
        assert store.resolve(page.image_path).exists()          # really on disk


def test_render_dpi_scales_dimensions(sample_pdf: Path, tmp_path: Path) -> None:
    low = render_pdf(sample_pdf, ProjectStore(tmp_path / "lo"), dpi=100).pages[0]
    high = render_pdf(sample_pdf, ProjectStore(tmp_path / "hi"), dpi=200).pages[0]
    assert high.width_px == 2 * low.width_px
    assert high.height_px == 2 * low.height_px


def test_render_records_source_hash(sample_pdf: Path, tmp_path: Path) -> None:
    project = render_pdf(sample_pdf, ProjectStore(tmp_path / "proj"))
    expected = hashlib.sha256(sample_pdf.read_bytes()).hexdigest()
    assert project.source_sha256 == expected
    assert project.source_filename == "sample.pdf"


def test_crop_box_path_follows_store_convention(sample_pdf: Path, tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "proj")
    project = render_pdf(sample_pdf, store, dpi=100)
    page = project.pages[1]
    box = Box(bbox=BoundingBox(x0=0.0, y0=0.0, x1=1.0, y1=0.5), type=BoxType.PROSE, order=3)

    crop_path = crop_box(store, page, box)
    assert crop_path == store.resolve(store.crop_image_relpath(1, 3))


























