"""Capture guard manager combining duplicate detection and black-frame heuristics."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from capture.duplicate_guard import DuplicateGuard


class CaptureGuards:
    """Stateful guard aggregator."""

    def __init__(self) -> None:
        self.dup = DuplicateGuard()

    def reset(self) -> None:
        """Clear guard state between runs."""
        self.dup = DuplicateGuard()

    def check(self, image_path: Path, is_black: bool) -> Tuple[bool, str]:
        """Return (should_stop, reason)."""
        if self.dup.check(image_path, is_black):
            return True, "Duplicate or black frame detected"
        return False, ""
