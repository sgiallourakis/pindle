"""
rendering.py

Rendering: turn a source PDF into page images, and crop box regions from them.

This is the first layer that touches the outside world's messy realities - a real PDF file, real pixels - so it leans on everything built below it:

-   ``model``     gives it Project/Page/Box to populate,
-   ``geometry``  converts a box's normalized coordinates into the exact pixel rectangle to cut (``to_pixel_ints``),
-   ``storage``   tells it where on disk each page image and crop belongs.

Two public functions:
-   ``render_pdf``  rasterizes every page to a PNG and returns a populated Project.
-   ``crop_box``    cuts a single labelled region out of its page image.

"""


from __future__ import annotations

import hashlib
from pathlib import Path

import fitz # PyMuPDF
from PIL import Image

from .geometry import to_pixel_ints
from .model import BookMetadata, Box, Page, Project
from .storage import ProjectStore

DEFAULT_DPI = 200


def _sha256_of_file(path: Path) -> str:
    """
    Hash a file in chunks, so we never load a large PDF fully into memory.

    Stored on the Project for integrity checking: it pins the manifest to 
    the exact source PDF it was labelled against.
    """
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()

def render_pdf(
    pdf_path: str | Path,
    store: ProjectStore,
    *,
    dpi: int = DEFAULT_DPI,
    metadata: BookMetadata | None = None,
    tool_version: str | None = None,
    labeler: str | None = None,
) -> Project:
    """
    Render every page of ``pdf_path`` to a PDN under the store's pages/dir,
    and return a Project populated with one Page per rendered page.

    Note: This writes the page *images* to disk but does not save the manifest,
    then the caller decides when to persist the Project (typically after labelling),
    via ``store.save(project)``.
    """

    pdf_path = Path(pdf_path)
    if tool_version is None:
        from pindle import __version__

        tool_version = __version__

    store.init_dirs()
    document = fitz.open(pdf_path)
    pages: list[Page] = []

    for index in range(document.page_count):
        pixmap = document.load_page(index).get_pixmap(dpi=dpi)

        # Force RGB: a CMYK or otherwise non-RGB page would confuse PIL and
        # produce wrong colors. (px.n counts channels; subtracting alpha
        # leaves the color channels, if there is more than 3 its not RGB.)

        if pixmap.n - pixmap.alpha > 3:
            pixmap = fitz.Pixmap(fitz.csRGB, pixmap)

        relpath = store.page_image_relpath(index)
        pixmap.save(store.resolve(relpath))

        pages.append(
            Page(
                index = index,
                width_px = pixmap.width,
                height_px = pixmap.height,
                dpi = dpi,
                image_path = relpath,
            )
        )

    document.close()

    return Project(
        source_filename = pdf_path.name,
        source_sha256 = _sha256_of_file(pdf_path),
        metadata = metadata or BookMetadata(title = pdf_path.stem),
        tool_version = tool_version,
        labeler = labeler,
        pages = pages,
    )

def crop_box(store: ProjectStore, page: Page, box: Box) -> Path:
    """
    Cut ``box``'s region out of ``page``'s rendered image, save it as a PNG,
    and return the path to the crop.
 
    This is where the normalized-coordinate design pays off: the box stored a
    resolution-independent fraction, and here we project it onto *this* page's
    actual pixel dimensions to get the exact rectangle to cut.
    """   
    if page.image_path is None:
        raise ValueError(f"page {page.index} has no rendered image to crop from")

    left, upper, right, lower = to_pixel_ints(box.bbox, page.width_px, page.height_px) 

    with Image.open(store.resolve(page.image_path)) as image:
        crop = image.crop((left, upper, right, lower))

        store.crops_dir.mkdir(parents=True, exist_ok=True)
        out_relpath = store.crop_image_relpath(page.index, box.order)
        out_path = store.resolve(out_relpath)
        crop.save(out_path)

    return out_path


















