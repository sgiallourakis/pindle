"""pindle: convert boxed PDF textbook pages into reflowable EPUB."""

from .geometry import PixelRect, from_pixels, to_pixel_ints, to_pixels
from .rendering import DEFAULT_DPI, crop_box, render_pdf
from .storage import ProjectStore, StorageError
from .extraction import extract_text
from .assembler import build_epub, populate_content
from .model import (
    BookMetadata,
    BoundingBox,
    Box,
    BoxType,
    ContentBlock,
    Correction,
    Page,
    Project,
    Provenance,
    ProvenanceSource,
    RenderStrategy,
)

__version__ = "0.1.0"

__all__ = [
    "BookMetadata",
    "BoundingBox",
    "Box",
    "BoxType",
    "build_epub",
    "ContentBlock",
    "Correction",
    "DEFAULT_DPI",
    "extract_text",
    "Page",
    "PixelRect",
    "Project",
    "ProjectStore",
    "Provenance",
    "ProvenanceSource",
    "RenderStrategy",
    "StorageError",
    "crop_box",
    "populate_content",
    "from_pixels",
    "render_pdf",
    "to_pixel_ints",
    "to_pixels",
]