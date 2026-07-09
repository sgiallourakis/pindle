"""The domain model for a boxing project.
 
This module is deliberately pure: it has no knowledge of PDFs, images, EPUB,
or the filesystem. It describes *what the data is* and enforces its invariants.
Everything that touches the outside world (PyMuPDF, ebooklib, Streamlit) is a
separate layer built around this one.
 
pydantic earns its place here precisely because this is the boundary where
untrusted data arrives -- from a hand-authored JSON manifest, or from the
drawing canvas. Validators let us state invariants once and have them checked
on every load.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Iterator
from pydantic import BaseModel, ConfigDict, Field, model_validator

class BoxType(str, Enum):
	"""What a region *is*, drive how the assembler treats it."""

	PROSE = "prose"
	HEADING = "heading"
	EQUATION = "equation"
	FIGURE = "figure"
	TABLE = "table"
	CAPTION = "caption"

class RenderStrategy(str, Enum):
	"""How a region should be *rendered* -- independent of what it is.
	Kept separate from BoxType on purpose: an equation is always an equation, 
	but whether it ships as a cropped image or as MathML is a policy decision 
	that can change without re-labeling.
	"""

	AUTO = "auto"			# let the assembler decide
	IMAGE = "image"			# crop the region and embed as a picture
	MATHML = "mathml"		# recognise to MathML (later phase; falls back to image)

class ProvenanceSource(str, Enum):
	"""Where a box cam from. Backfilling this later is impossible, so it is captured
	from day one even though model pre-detection does not exist yet.
	"""

	MANUAL = "manual"
	MODEL_PROPOSED = "model_proposed"




# -------------------------- #
# Value Objects
# -------------------------- #

class BoundingBox(BaseModel):
	"""
	A Rectangle in *normalized* coordindates:
	fractions of page width/height, each in [0, 1].
	Resolution-independent, so the same box is valid no matter
	the DPI the page is rendered at.

	Its frozen, becuase a bounding box is a value: two boxes with the same
	number are interchangable, and you never want to mutate one in place by 
	accident."""

	model_config = ConfigDict(frozen = True)

	x0: float = Field(ge = 0.0, le = 1.0, description = "left edge, fraction of width")
	y0: float = Field(ge = 0.0, le = 1.0, description = "top edge, fraction of height")
	x1: float = Field(ge = 0.0, le = 1.0, description = "right edge, fraction of width")
	y1: float = Field(ge = 0.0, le = 1.0, description = "bottom edge, fraction of height")

	@model_validator(mode = "after")
	def _check_ordering(self) -> "BoundingBox":
		# Field constraints already guarantee each value is [0,1]; here
		# we chek the cross-field invariant that the rectangle is non-degenerate 
		if self.x1 <= self.x0:
			raise ValueError(f"x1 ({self.x1}) must be greater than x0 ({self.x0})")
		if self.y1 <= self.y0:
			raise ValueError(f"y1 ({self.y1}) must be greater than y0 ({self.y0})")
		return self

	@property
	def width(self) -> float:
		return self.x1 - self.x0

	@property 
	def height(self) -> float:
		return self.y1 - self.y0

class Correction(BaseModel):
	"""
	One human edit to a model-proposed box. When pre-detection exists,
	each of these is a hard-negative training example -- the most valuable kind 
	"""

	field: str
	before: str
	after: str
	at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Provenance(BaseModel):
	"""Audit trail for a single box."""

	source: ProvenanceSource = ProvenanceSource.MANUAL
	model_name: str | None = None
	model_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
	corrections: list[Correction] = Field(default_factory=list)


class ContentBlock(BaseModel):
	"""Extracted content. Populated by the *assembler*, not the labeler, which
	is why every field is optional and defaults empty. The labeler only draws and
	types; this gets filled in downstream.
	"""

	text: str | None = None
	mathml: str | None = None
	latex: str | None = None
	image_path: str | None = None
	alt_text: str | None = None
	

# --------------------------------------------------- #
# The three-level hierarchy: Project -> Page -> Box
# --------------------------------------------------- #

class Box(BaseModel):
	"""One labelled region on a page."""

	bbox: BoundingBox
	type: BoxType
	order: int = Field(ge=1, description="reading order within the page (1-based)")
	continues_previous: bool = False
	render_strategy: RenderStrategy = RenderStrategy.AUTO
	content: ContentBlock = Field(default_factory=ContentBlock)
	provenance: Provenance = Field(default_factory=Provenance)



class Page(BaseModel):
	"""One rendered page of the source PDF and its boxes."""

	index: int = Field(ge=0, description="0-based page number in the PDF")
	width_px: int = Field(gt=0, description="rendered image width in pixels")
	height_px: int = Field(gt=0, description="rendered image height in pixels")
	dpi: int = Field(gt=0)
	image_path: str | None = None # None until the page has been rendered
	boxes: list[Box] = Field(default_factory=list)

	@model_validator(mode="after")
	def _check_unique_order(self) -> "Page":
		"""
		Note: this fires at construction and on full re-validation 
	    (e.g. when loading a manifest). Appending to '.boxes' afterwords is NOT
	    re-validated automatically, it is a deliberate, documented limitation for
	    v1. Re-create or re-validate the Page if you mutate the list.
		"""
		orders = [box.order for box in self.boxes]
		if len(orders) !=len(set(orders)):
			raise ValueError(f"duplicate order numbers on page {self.index}: {orders}")
		return self

	def boxes_in_order(self) -> list[Box]:
		return sorted(self.boxes, key = lambda box: box.order)



class BookMetadata(BaseModel):
	title: str 
	edition: str | None = None
	subject: str | None = None



class Project(BaseModel):
	"""One uploaded PDF and all its associated data are the root of the manifest."""

	source_filename: str
	metadata: BookMetadata
	tool_version: str
	source_sha256: str | None = None
	labeler: str | None = None
	pages: list[Page] = Field(default_factory=list)

	def pages_in_order(self) -> list[Page]:
		return sorted(self.pages, key=lambda page: page.index)

	def iter_boxes(self) -> Iterator[tuple[Page, Box]]:
		"""
		Walk the whole document in reading order: pages by index, then boxes
		by their order within each page. This is exactly the stream the assmebler
		consumes to build the EPUB.
		
		A generator rather than a list so the assembler can process
		arbitrarily large books without materialising every box at once.
		"""
		for page in self.pages_in_order():
			for box in page.boxes_in_order():
				yield page, box

























