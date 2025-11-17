"""Store and convert capture rectangles."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from utils.scale import ScaleInfo, logical_rect_to_physical


Rect = Tuple[int, int, int, int]


@dataclass
class RectStore:
    logical: Optional[Rect] = None
    physical: Optional[Rect] = None
    scale: Optional[ScaleInfo] = None

    def set_logical(self, rect: Rect, scale: ScaleInfo) -> None:
        self.logical = rect
        self.scale = scale
        self.physical = logical_rect_to_physical(rect, scale)

    def get_physical(self) -> Rect:
        if self.physical is None:
            raise ValueError("Physical rect not set")
        return self.physical

    def get_scale(self) -> ScaleInfo:
        if self.scale is None:
            raise ValueError("Scale not set")
        return self.scale

    def get_logical(self) -> Rect:
        if self.logical is None:
            raise ValueError("Logical rect not set")
        return self.logical
