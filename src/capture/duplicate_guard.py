"""Detect duplicate/black frames heuristically."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional


def _hash_file(path: Path, limit_bytes: int = 1024 * 64) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        chunk = f.read(limit_bytes)
        h.update(chunk)
    return h.hexdigest()


class DuplicateGuard:
    def __init__(self) -> None:
        self.prev_hash: Optional[str] = None
        self.black_count: int = 0

    def check(self, image_path: Path, is_black: bool) -> bool:
        """Return True if considered duplicate/black and should trigger retry/stop."""
        h = _hash_file(image_path)
        duplicate = h == self.prev_hash
        self.prev_hash = h

        if is_black:
            self.black_count += 1
        else:
            self.black_count = 0

        # heuristics: two consecutive black frames OR duplicate frame
        return duplicate or self.black_count >= 2

