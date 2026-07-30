"""Text extraction: pull the actual characters out of a labelled box.

Where rendering produces *pixels* (a picture of the page), this reads *text* —
the real characters stored in the PDF's text layer, underneath the visual.
Two different things extracted from the same PDF: the image is for the human to
draw boxes on (and for image fallbacks); the text is what makes a reflowable
EPUB possible.

Key idea: a box stores its region as normalized fractions (0–1). To crop, we
projected those onto the page's *pixel* dimensions. To extract text, we project
the same fractions onto the page's *point* dimensions — PDF points (1/72 inch),
the coordinate system PyMuPDF's clip rectangle speaks.

Scope note (v1): this returns text faithfully, including the PDF's original line
breaks and any hyphenation across line ends. Cleaning that into reflowed
paragraphs is milestone 6. An *empty* result is not an error — it means the
region has no text layer (e.g. a scanned page), the signal to fall back to a
cropped image.
"""

from __future__ import annotations

import fitz

from .model import Box, Page

def extract_text(document: fitz.Document, page: Page, box: Box) -> str:
    """Return the text inside ``box`` region on ``page``.
    
    ``document`` in an already-open PDF (open once, extract many boxes - don't
    reopen per box). Onlt ``page.index`` is used to find the matching PDF page;
    the point dimensions come from the PDF itself, not the Page's stored pixel
    size. An empty string means "no text here" (likely a scan).
    """
    pdf_page = document.load_page(page.index)
    rect = pdf_page.rect    
    # Project the normalized box (0–1) into PDF point space. Same
    # multiply-by-dimension move as geometry.to_pixels, but against the page's
    # point size. Adding rect.x0 / rect.y0 handles PDFs whose origin isn't (0,0).
    clip = fitz.Rect(
        rect.x0 + box.bbox.x0 * rect.width,
        rect.y0 + box.bbox.y0 * rect.height,
        rect.x0 + box.bbox.x1 * rect.width,
        rect.y0 + box.bbox.y1 * rect.height,
    )
    print("CLIP:", clip, "PAGE RECT:", rect)

    text = pdf_page.get_text("text", clip=clip)
    return text.strip()

































