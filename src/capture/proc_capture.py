"""Subprocess-friendly capture function for mss/Pillow."""
from __future__ import annotations

from pathlib import Path
from typing import Tuple


Rect = Tuple[int, int, int, int]


def capture_rect(rect: Rect, dest: Path) -> None:
    import mss
    from PIL import Image

    monitor = {"top": rect[1], "left": rect[0], "width": rect[2], "height": rect[3]}
    with mss.mss() as sct:
        shot = sct.grab(monitor)
        img = Image.frombytes("RGB", shot.size, shot.rgb)
        img.save(dest)
