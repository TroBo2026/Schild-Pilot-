"""Shared resource limits for raster images used by dataset tools.

Keep the intake converter and the standalone annotation preview on the same
pixel budget so a local preview cannot bypass the dataset preparation guard.
"""
from __future__ import annotations

from pathlib import Path

MAX_IMAGE_PIXELS = 40_000_000


def validate_image_dimensions(
    width: object,
    height: object,
    image_path: Path | str,
) -> tuple[int, int]:
    """Reject invalid or excessively large raster dimensions."""
    if type(width) is not int or type(height) is not int or width <= 0 or height <= 0:
        raise ValueError(f"Ungültige Bildmaße: {image_path}")
    if width * height > MAX_IMAGE_PIXELS:
        raise ValueError(
            f"Bild überschreitet das Limit von {MAX_IMAGE_PIXELS:,} Pixeln "
            f"({width}x{height}): {image_path}"
        )
    return width, height
