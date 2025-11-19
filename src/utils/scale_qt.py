"""Qt-specific display scaling detection.

Qt provides devicePixelRatio() which directly gives us the logical-to-physical
scale factor. This module provides a Qt-compatible wrapper that returns the
same ScaleInfo dataclass used by the Tkinter version.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from utils.scale import ScaleInfo


def detect_scale_qt(qwidget: QWidget) -> ScaleInfo:
    """Detect display scale factor using Qt's devicePixelRatio().

    Args:
        qwidget: Any QWidget instance (typically the main window or screen widget)

    Returns:
        ScaleInfo with logical_to_physical and physical_to_logical ratios.

    Example:
        >>> from PySide6.QtWidgets import QApplication, QMainWindow
        >>> app = QApplication([])
        >>> window = QMainWindow()
        >>> scale_info = detect_scale_qt(window)
        >>> # On Retina display: scale_info.logical_to_physical == 2.0
        >>> # On standard display: scale_info.logical_to_physical == 1.0

    Notes:
        - Qt coordinates are already in logical units
        - RangeSelector returns logical coordinates, which must be converted
          to physical coordinates using logical_rect_to_physical() before
          passing to mss.grab() or pyautogui
        - This maintains compatibility with the Tkinter version's ScaleInfo
    """
    ratio = qwidget.devicePixelRatio()

    # Ensure ratio is positive
    if ratio <= 0:
        ratio = 1.0

    return ScaleInfo(
        logical_to_physical=ratio,
        physical_to_logical=1.0 / ratio
    )
