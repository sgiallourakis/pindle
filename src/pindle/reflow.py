"""
Reflow: turn raw extracted text into clean, flowing paragraphs.

Text pulled from a PDF carries the page's *visual* line breaks - single
newlines where the text wrapped to fit the column, and hypens where a word
was split across a wrap. In a reflowable EPUB the reader's device decides where lines wrap,
so those artifacts have to go: wrap-newlines become spaces, split words
are rejoined, but *real* paragraphs breaks (blank lines) are preserved.

The pipelin, in order (order matters - paragraph splitting must precede line
joining, or separate paragraphs would merge):

1. Split into paragraph blocks on blank lines.
2. Within each block, join the wrapped lines: a line ending in a hyphen is
    de-hyphenated (join tight, drop the hyphen); otherwise join with a space.
3. Collapse stray whitespace.
4. Rejoin the cleaned blocks with a blank line between them.

1 limitations: PDFs that use no blank line between paragraphs can't be split
(the whole column becomes one paragraph), and a legitimately hyphenated word
that happens to land at a line end (``well-\\nknown``) is wrongly fused. Both
are rare and hard to solve without a dictionary; left for later.
"""

from __future__ import annotations

import re

# One or more blank lines (newlin, optional whitespace, newline) = a real
# paragraph break. This is what separates blocks in step 1.
_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")

# Runs of horizontal whitespace, for the tidy-up in step 3.
_MULTISPACE = re.compile(r"[ \t]+")


def _join_lines(block: str) -> str:
    """
    JOin the wrapped lines of a single paragraph block into one string.

    Walks the lines, and at each seam decdies based on how the text so far
    ends: a trailing hyphen means a word was split across the wrap (drop the
    hyphen, join with no space); anything else is a normal wrap (join with
    a space).
    """
    lines = block.split("\n")
    result = lines[0].strip()

    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        if result.endswith("-"):
            result = result[:-1] + line     # de-hyphenate: drop '-', no space
        else:
            result = result + " " + line    # normal wrap: join with a space
    return result

def reflow_text(raw: str) -> str:
    """Turn raw extracted text into clean paragraphs separated by blank lines."""
    blocks = _PARAGRAPH_BREAK.split(raw)

    paragraphs = []
    for block in blocks:
        joined = _join_lines(block)
        joined = _MULTISPACE.sub(" ", joined).strip()
        if joined:
            paragraphs.append(joined)

    return "\n\n".join(paragraphs)


























