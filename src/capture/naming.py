"""Filename generation with zero-padding and collision checking."""

from __future__ import annotations

from pathlib import Path


def next_filename(base_dir: Path, pattern: str, seq: int) -> Path:
    filename = pattern % seq if "%" in pattern else pattern.format(seq)
    path = base_dir / filename
    if path.exists():
        raise FileExistsError(f"File already exists: {path}")
    return path

