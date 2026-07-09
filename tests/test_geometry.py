"""Tests for coordinate conversion.
 
The headline test is property-based: instead of a handful of hand-picked
examples, hypothesis generates hundreds of valid boxes and page sizes and
checks the round-trip law holds for all of them. That is a much stronger claim
than "it works on the three cases I thought of," and hypothesis will shrink any
failure to a minimal counterexample.
"""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pindle.geometry import from_pixels, to_pixel_ints, to_pixels 
from pindle.model import BoundingBox

@st.composite
def bounding_boxes(draw: st.DrawFn) -> BoundingBox:
    """Generate valid normalized boxes: 0 <= x0 < x1 <= 1, likewise for y.
 
    A small minimum gap keeps boxes non-degenerate and avoids hypothesis
    fixating on zero-width slivers, which are valid-but-uninteresting here.
    """
    floats = st.floats(min_value = 0.0, max_value = 1.0, allow_nan = False, allow_infinity = False)
    x0 = draw(floats.filter(lambda v: v <= 0.999))
    y0 = draw(floats.filter(lambda v: v <= 0.999))
    x1 = draw(st.floats(min_value = x0 + 1e-3, max_value = 1.0, allow_nan = False, allow_infinity = False))
    y1 = draw(st.floats(min_value = y0 + 1e-3, max_value = 1.0, allow_nan = False, allow_infinity = False))
    return BoundingBox(x0 = x0, y0 = y0, x1 = x1, y1 = y1)


page_dims = st.integers(min_value = 100, max_value = 20_000)


@given(bounding_boxes(), page_dims, page_dims)
def test_pixel_roundtrip_is_identity(bbox: BoundingBox, width: int, height: int) -> None:
	"""from_pixels(to_pixels(b)) == b, for any box and any page size."""
	recovered = from_pixels(to_pixels(bbox, width, height), width, height)
	assert recovered.x0 == pytest.approx(bbox.x0, abs = 1e-9)
	assert recovered.y0 == pytest.approx(bbox.y0, abs = 1e-9)
	assert recovered.x1 == pytest.approx(bbox.x1, abs = 1e-9)
	assert recovered.y1 == pytest.approx(bbox.y1, abs = 1e-9)

def test_to_pixels_known_values() -> None:
	bbox = BoundingBox(x0 = 0.0, y0 = 0.0, x1 = 0.5, y1 = 0.5)
	rect = to_pixels(bbox, width_px = 1000, height_px = 2000)
	assert (rect.x0, rect.y0, rect.x1, rect.y1) == (0.0, 0.0, 500.0, 1000.0)
	assert (rect.width == 500.0)
	assert (rect.height == 1000.0)

def test_to_pixel_ints_rounds_outward() -> None:
	# 0.3334 * 900 = 300.06 -> floor 300; 0.6667 * 900 = 600.03 -> ceil 601
	bbox = BoundingBox(x0 = 0.3334, y0 = 0.3334, x1 = 0.6667, y1 = 0.6667)
	assert to_pixel_ints(bbox, 900, 900) == (300, 300, 601, 601)


