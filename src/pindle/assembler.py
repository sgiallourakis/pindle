"""
src/pindle/assembler.py

An EPUB is a zip of XHTML files plus a manifest and table of contents; ebooklib handles the packaging.

populate_content(document, store, project):
    Fills each box's ContentBlock in place. Text boxes (prose/heading/caption) get extracted text;
    image boxes (figure/equation/table) get a saved crop and its relative path.

build_epub(project, store, output_path, *, language="en") -> Path:
    Walks boxes in reading order. each heading starts a new chapter; prose and captions
    become <p>, images become embedded <img>. Writes the .epub and returns its path.

v1 limitations: prose keeps raw line breaks (reflow is milestone 6);
continues_previous is ignored (every box is its own block).
"""

from __future__ import annotations
from ebooklib import epub
import html
import uuid

from pathlib import Path
from .extraction import extract_text
from .model import BoxType, Project
from .rendering import crop_box
from .storage import ProjectStore
from .reflow import reflow_text

_TEXT_TYPES = {BoxType.PROSE, BoxType.HEADING, BoxType.CAPTION}
_IMAGE_TYPES = {BoxType.FIGURE, BoxType.EQUATION, BoxType.TABLE}

def populate_content(document, store: ProjectStore, project: Project) -> None:
    """Fill every box's content in place: text fot text-boxes, a saved crop for
    image-boxes."""
    for page, box in project.iter_boxes():
        if box.type in _TEXT_TYPES:
            text = extract_text(document, page, box)
            if box.type in (BoxType.PROSE, BoxType.CAPTION):
                text = reflow_text(text)
            box.content.text = text
        else:
            crop_box(store, page, box) #3 writes the PNG under the store's crops/
            box.content.image_path = store.crop_image_relpath(page.index, box.order)

def build_epub(project: Project, store: ProjectStore, output_path: str | Path, *, language: str = "en",) -> Path:
    """Assemble ``project`` populated boxes into an EPUB at ``ouput_path``."""
    book = epub.EpubBook()
    book.set_identifier(project.source_sha256 or str(uuid.uuid4()))
    book.set_title(project.metadata.title)
    book.set_language(language)
    if project.labeler:
        book.add_author(project.labeler)

    chapters: list[epub.EpubHtml] = []
    parts: list[str] = []               # HTML fragments for the chapter being built.
    title = "Introduction"              # title of the chapter being built

    def flush() -> None:
        """Close the current chapter, if it has any content."""
        nonlocal parts
        if not parts:
            return
        chapter = epub.EpubHtml(
            title=title,
            file_name=f"chap_{len(chapters) + 1:03d}.xhtml",
            lang=language,
        )
        chapter.content = "<html><body>" + "".join(parts) + "</body></html>"
        book.add_item(chapter)
        chapters.append(chapter)
        parts = []

    for page, box in project.iter_boxes():
        if box.type is BoxType.HEADING:
            flush() # a heading starts a new chapter
            title = box.content.text or f"Section {len(chapters) + 1}"
            parts = [f"<h1>{html.escape(title)}</h1>"]
        elif box.type in _IMAGE_TYPES:
            if box.content.image_path:
                data = store.resolve(box.content.image_path).read_bytes()
                internal = f"images/p{page.index:04d}_b{box.order:03d}.png"
                book.add_item(
                    epub.EpubImage(
                        uid=f"img_{page.index}_{box.order}",
                        file_name=internal,
                        media_type="image/png",
                        content=data,
                    )
                )
                alt = html.escape(box.content.alt_text or box.type.value)
                parts.append(f'<img src="{internal}" alt="{alt}"/>')
        else:  # PROSE or CAPTION
            css = ' class="caption"' if box.type is BoxType.CAPTION else ""
            parts.append(f"<p{css}>{html.escape(box.content.text or '')}</p>")

    flush()     # close teh final chapter

    if not chapters:  # a project with no content still yields a valid EPUB
        empty = epub.EpubHtml(title=project.metadata.title, file_name="chap_001.xhtml", lang=language)
        empty.content = "<html><body></body></html>"
        book.add_item(empty)
        chapters.append(empty)

    book.toc = chapters
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav", *chapters]

    output_path = Path(output_path)
    epub.write_epub(str(output_path), book)
    return output_path















