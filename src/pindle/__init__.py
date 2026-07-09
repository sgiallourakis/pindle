"""pindle: convert boxed PDF textbook pages into reflowable EPUB."""

from .geometry import PixelRect, from_pixels, to_pixel_ints, to_pixels
from .rendering import DEFAULT_DPI, crop_box, render_pdf
from .storage import ProjectStore, StorageError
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
    "ContentBlock",
    "Correction",
    "DEFAULT_DPI",
    "Page",
    "PixelRect",
    "Project",
    "ProjectStore",
    "Provenance",
    "ProvenanceSource",
    "RenderStrategy",
    "StorageError",
    "crop_box",
    "from_pixels",
    "render_pdf",
    "to_pixel_ints",
    "to_pixels",
]