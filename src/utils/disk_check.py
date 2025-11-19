"""Disk space estimation helper (pure)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional


def estimate_required_bytes(bytes_per_image: int, remaining_images: int) -> int:
    """Return estimated additional bytes needed for remaining captures."""
    if bytes_per_image <= 0 or remaining_images <= 0:
        return 0
    return bytes_per_image * remaining_images


def has_enough_space(
    target_dir: Path,
    bytes_per_image: int,
    remaining_images: int,
    safety_factor: float = 1.2,
    free_bytes_override: Optional[int] = None,
) -> bool:
    """Check if disk has enough space given estimate.

    safety_factor pads the estimate to allow overhead.
    free_bytes_override is for tests.
    """
    estimated = int(estimate_required_bytes(bytes_per_image, remaining_images) * safety_factor)
    if estimated == 0:
        return True
    if free_bytes_override is not None:
        free_bytes = free_bytes_override
    else:
        usage = shutil.disk_usage(target_dir)
        free_bytes = usage.free
    return free_bytes >= estimated


def estimate_png_bytes_from_rect(width: int, height: int, overhead: float = 1.1) -> int:
    """Rough PNG size estimate from pixel dimensions (RGB, no compression).

    Uses width * height * 3 bytes, padded by overhead (default +10%).
    """

    if width <= 0 or height <= 0:
        return 0
    base = width * height * 3
    return int(base * overhead)
