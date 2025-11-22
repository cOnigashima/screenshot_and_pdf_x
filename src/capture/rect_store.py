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
    screen_physical_size: Optional[Tuple[int, int]] = None
    screen_logical_geometry: Optional[Tuple[int, int, int, int]] = None
    screen_native_geometry: Optional[Tuple[int, int, int, int]] = None
    screen_name: Optional[str] = None

    def set_logical(
        self,
        rect: Rect,
        scale: ScaleInfo,
        screen_physical_size: Optional[Tuple[int, int]] = None,
        screen_logical_geometry: Optional[Tuple[int, int, int, int]] = None,
        screen_native_geometry: Optional[Tuple[int, int, int, int]] = None,
        screen_name: Optional[str] = None,
    ) -> None:
        self.logical = rect
        self.scale = scale
        self.screen_physical_size = screen_physical_size
        self.screen_logical_geometry = screen_logical_geometry
        self.screen_native_geometry = screen_native_geometry
        self.screen_name = screen_name
        self.physical = self._convert_to_physical(rect, scale)

    def get_physical(self) -> Rect:
        if self.physical is None:
            raise ValueError("Physical rect not set")
        return self.physical

    def get_scale(self) -> ScaleInfo:
        if self.scale is None:
            raise ValueError("Scale not set")
        return self.scale

    def get_screen_physical_size(self) -> Optional[Tuple[int, int]]:
        return self.screen_physical_size

    def get_logical(self) -> Rect:
        if self.logical is None:
            raise ValueError("Logical rect not set")
        return self.logical

    def _convert_to_physical(self, rect: Rect, scale: ScaleInfo) -> Rect:
        if self.screen_logical_geometry and self.screen_native_geometry:
            log_x, log_y, _, _ = self.screen_logical_geometry
            native_x, native_y, _, _ = self.screen_native_geometry

            rel_x = rect[0] - log_x
            rel_y = rect[1] - log_y
            phys_left = native_x + int(round(rel_x * scale.logical_to_physical))
            phys_top = native_y + int(round(rel_y * scale.logical_to_physical))
            phys_width = int(round(rect[2] * scale.logical_to_physical))
            phys_height = int(round(rect[3] * scale.logical_to_physical))
            return (phys_left, phys_top, phys_width, phys_height)

        return logical_rect_to_physical(rect, scale)
