"""Simple filename generation with zero-padding."""

from __future__ import annotations

from pathlib import Path


def next_filename(base_dir: Path, pattern: str, seq: int) -> Path:
    """Generate simple sequential filename.

    Args:
        base_dir: Directory to save the file
        pattern: Filename pattern with %d or {} placeholder (e.g., "page_%04d.png")
        seq: Sequence number

    Returns:
        Path object with format: {pattern % seq}
        Example: page_0001.png

    Raises:
        FileExistsError: If the generated filename already exists
    """
    # Generate filename from pattern
    filename = pattern % seq if "%" in pattern else pattern.format(seq)

    path = base_dir / filename
    if path.exists():
        raise FileExistsError(f"File already exists: {path}")
    return path

