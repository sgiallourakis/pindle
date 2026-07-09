"""Conversion between normalized box coordinates and pixel coordinates.
 
The model stores boxes as fractions of the page (resolution-independent). To
crop a region from a rendered page image, or to receive coordinates from the
drawing canvas, we need pixels. That conversion lives here, isolated and pure.
 
Two deliberate design choices worth noticing:
 
1. `PixelRect` is a plain ``dataclass``, not a pydantic model. pydantic is for
   the *boundary* -- data arriving from disk or the UI that must be validated.
   This is an internal compute result; it never gets serialized and never
   arrives untrusted, so a lightweight dataclass is the right tool. Not
   everything needs to be a BaseModel.
 
2. The core conversions work in *floats* and are an exact inverse pair (modulo
   floating-point rounding). Quantising to whole pixels is lossy -- you cannot
   crop a fractional pixel -- so that rounding is pushed out to a separate
   function, ``to_pixel_ints``, called only at the actual crop boundary. Keep
   the lossy step out of the reversible math.
"""

from __future__ import annotations
from dataclasses import dataclass
from .model import BoundingBox
import math



@dataclass(frozen=True)
class PixelRect:
   """A rectangle in pixels on a specific rendered page image."""

   x0: float
   y0: float
   x1: float
   y1: float

   @property
   def width(self) -> float:
      return self.x1 - self.x0

   @property
   def height(self) -> float:
      return self.y1 - self.y0

def to_pixels(bbox: BoundingBox, width_px: int, height_px: int) -> PixelRect:
   """Project a normalized box onto a page of the given pixel dimensions."""
   return PixelRect(
      x0 = bbox.x0 * width_px,
      y0 = bbox.y0 * height_px,
      x1 = bbox.x1 * width_px,
      y1 = bbox.y1 * height_px
   )


def from_pixels(rect: PixelRect, width_px: int, height_px: int) -> BoundingBox:
   """Normalize a pixel rectangle back to fractions of the page.


   The exact inverse of ''to_pixels'' for the same ''width_px''/''height_px''.
   """
   return BoundingBox(
      x0 = rect.x0 / width_px,
      y0 = rect.y0 / height_px,
      x1 = rect.x1 / width_px,
      y1 = rect.y1 / height_px,
   )



def to_pixel_ints(bbox: BoundingBox, width_px: int, height_px: int) -> tuple[int, int, int, int]:
   """Pixel box as integers, ready to hand to an image cropper (PIL's crop,
   or a PyMuPDF clip rect). Lossy is wheer sub-pixel precision is intentionally discarded. 
   Edges are floored/ceiled outward so the crop never clips content off the inside of the box.
   """
   

   px = to_pixels(bbox, width_px, height_px)
   return(
      math.floor(px.x0),
      math.floor(px.y0),
      math.ceil(px.x1),
      math.ceil(px.y1),
   )






















































