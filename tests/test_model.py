"""Tests for the domain model's invariants and the reading-order walk."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from pindle.model import (
	BookMetadata,
	BoundingBox,
	Box,
	BoxType,
	Page,
	Project,
)



def _box(order: int, x0: float = 0.1) -> Box:
	return Box(
		bbox = BoundingBox(x0 = x0, y0 = 0.1, x1 = x0 + 0.2, y1 = 0.3),
		type = BoxType.PROSE,
		order = order,
	)




# --- BoundingBox Validation ------------------------#

def test_bbox_rejects_out_of_range() -> None:
	with pytest.raises(ValidationError):
		BoundingBox(x0=-0.1, y0=0.0, x1=0.5, y1=0.5)
	with pytest.raises(ValidationError):
		BoundingBox(x0=0.0, y0=0.0, x1=1.5, y1=0.5)


def test_bbox_rejects_degenerate_or_inverted() -> None:
	with pytest.raises(ValidationError):
		BoundingBox(x0=0.5, y0=0.0, x1=0.5, y1=0.5)  # zero width
	with pytest.raises(ValidationError):
		BoundingBox(x0=0.6, y0=0.0, x1=0.4, y1=0.5)  # x1 < x0

def test_bbox_is_frozen() -> None:
	bbox = BoundingBox(x0=0.0, y0=0.0, x1=0.5, y1=0.5)
	with pytest.raises(ValidationError):
		bbox.x0 = 0.2 #type: ignore[misc]


# ---Page Validation -------------------------------- #

def test_page_rejects_duplicate_order() -> None:
	with pytest.raises(ValidationError):
		Page(index=0, width_px=800, height_px=1200, dpi=150, boxes=[_box(1), _box(1, x0=0.5)])


def test_page_rejects_nonpositive_dimensions() -> None:
	with pytest.raises(ValidationError):
		Page(index=0, width_px=0, height_px=1200, dpi=150)


def test_boxes_in_order_sorts() -> None:
	page = Page(
		index=0, width_px=800, height_px=1200, dpi=150,
		boxes=[_box(3, x0=0.1), _box(1, x0=0.3), _box(2, x0=0.5)],
	)
	assert [b.order for b in page.boxes_in_order()] == [1,2,3]


# --- Project-level reading-order walk ---------------------------- #
def test_iter_boxes_walks_pages_then_order() -> None:
	project = Project(
		source_filename="calc.pdf",
		metadata=BookMetadata(title="Calculus"),
		tool_version="0.1.0",
		pages=[
			Page(index=1, width_px=800, height_px=1200, dpi=150, boxes=[_box(2), _box(1, x0=0.5)]),
			Page(index=0, width_px=800, height_px=1200, dpi=150, boxes=[_box(1)]),
		],
	)
	walk = [(page.index, box.order) for page, box in project.iter_boxes()]
	assert walk == [(0, 1), (1, 1), (1, 2)]
 
 
def test_box_defaults() -> None:
	box = _box(1)
	assert box.continues_previous is False
	assert box.render_strategy.value == "auto"
	assert box.content.text is None
	assert box.provenance.source.value == "manual"
	assert box.provenance.corrections == []























