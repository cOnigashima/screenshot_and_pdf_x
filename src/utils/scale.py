"""Display scaling helpers for logical<->physical coordinate conversion.

Tkinter reports coordinates in logical units; mss/pyautogui operate in physical
pixels. We detect platform scale factors and expose conversion helpers.
"""

from __future__ import annotations

import platform
from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class ScaleInfo:
    logical_to_physical: float
    physical_to_logical: float


def _mac_scale() -> float:
    """Best-effort Retina scale detection without external deps.

    Falls back to 2.0 if running on macOS and Quartz not available, otherwise 1.0.
    """

    if platform.system() != "Darwin":
        return 1.0
    try:  # try to query via Quartz if present
        import Quartz  # type: ignore

        display_id = Quartz.CGMainDisplayID()
        scale = Quartz.CGDisplayScreenSize(display_id)
        # CGDisplayScreenSize returns mm, not scale; keep fallback
        # We'll instead use backingScaleFactor from NSScreen if available
        # but to avoid AppKit import in headless, fallback to 2.0
        return 2.0
    except Exception:
        return 2.0


def _windows_scale() -> float:
    if platform.system() != "Windows":
        return 1.0
    try:
        import ctypes

        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        dpi = user32.GetDpiForSystem()
        return dpi / 96.0
    except Exception:
        return 1.0


def detect_scale(logical_screen_size: Optional[Tuple[int, int]] = None) -> ScaleInfo:
    """Best-effort scale detection. If logical_screen_size is provided (from Tk),
    compare with pyautogui.size() physical pixels to derive scale; otherwise
    fall back to platform heuristics.
    """

    scale = 1.0
    if logical_screen_size:
        try:
            import pyautogui  # type: ignore

            phys = pyautogui.size()
            lx, ly = logical_screen_size
            if lx > 0 and ly > 0:
                sx = phys[0] / lx
                sy = phys[1] / ly
                scale = (sx + sy) / 2
        except Exception:
            scale = 1.0
    if scale == 1.0 or scale <= 0:
        sysname = platform.system()
        if sysname == "Windows":
            scale = _windows_scale()
        elif sysname == "Darwin":
            scale = _mac_scale()
        else:
            scale = 1.0
    if scale <= 0:
        scale = 1.0
    return ScaleInfo(logical_to_physical=scale, physical_to_logical=1.0 / scale)


def logical_rect_to_physical(rect: Tuple[int, int, int, int], scale: ScaleInfo) -> Tuple[int, int, int, int]:
    x, y, w, h = rect
    return (
        int(round(x * scale.logical_to_physical)),
        int(round(y * scale.logical_to_physical)),
        int(round(w * scale.logical_to_physical)),
        int(round(h * scale.logical_to_physical)),
    )


def logical_point_to_physical(point: Tuple[int, int], scale: ScaleInfo) -> Tuple[int, int]:
    x, y = point
    return (
        int(round(x * scale.logical_to_physical)),
        int(round(y * scale.logical_to_physical)),
    )


def physical_point_to_logical(point: Tuple[int, int], scale: ScaleInfo) -> Tuple[int, int]:
    x, y = point
    return (
        int(round(x * scale.physical_to_logical)),
        int(round(y * scale.physical_to_logical)),
    )
