"""Qt drag-to-select overlay to choose capture rectangle."""

from __future__ import annotations

from typing import Tuple
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, QRect, QPoint
from PySide6.QtGui import QPainter, QPen, QColor, QFont

from utils.scale_qt import detect_scale_qt

Rect = Tuple[int, int, int, int]


class RangeSelector(QWidget):
    """Fullscreen translucent overlay for drag-to-select rectangle.

    Returns logical coordinates compatible with existing coordinate conversion.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setWindowOpacity(0.35)
        self.setCursor(Qt.CrossCursor)

        # Drag state
        self.start_pos: QPoint | None = None
        self.current_pos: QPoint | None = None
        self.result_rect: QRect | None = None
        self.cancelled = False

        # Scale info for display
        try:
            scale = detect_scale_qt(self)
            self.scale_text = f"scale ≈ {scale.logical_to_physical:.2f}x"
        except Exception:
            self.scale_text = "scale n/a"

        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def paintEvent(self, event) -> None:
        """Draw background, rectangle, crosshair, and instruction text."""
        painter = QPainter(self)

        # Black background
        painter.fillRect(self.rect(), QColor(0, 0, 0, 90))

        # Instruction text (top-left)
        painter.setPen(QColor(0, 0, 0))
        painter.setFont(QFont("Helvetica", 14, QFont.Bold))
        painter.drawText(12, 24, "ドラッグで範囲指定、Escでキャンセル")

        painter.setFont(QFont("Helvetica", 11))
        painter.drawText(14, 48, self.scale_text)

        # Draw rectangle if dragging
        if self.start_pos and self.current_pos:
            rect = QRect(self.start_pos, self.current_pos).normalized()

            # Red rectangle
            painter.setPen(QPen(QColor(255, 68, 68), 3))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(rect)

            # Crosshair (dashed lines)
            pen = QPen(QColor(0, 0, 0))
            pen.setStyle(Qt.DashLine)
            pen.setDashPattern([4, 2])
            painter.setPen(pen)

            # Horizontal line
            painter.drawLine(0, self.current_pos.y(), self.width(), self.current_pos.y())
            # Vertical line
            painter.drawLine(self.current_pos.x(), 0, self.current_pos.x(), self.height())

    def mousePressEvent(self, event) -> None:
        """Start drag selection."""
        if event.button() == Qt.LeftButton:
            self.start_pos = event.position().toPoint()
            self.current_pos = event.position().toPoint()
            self.update()

    def mouseMoveEvent(self, event) -> None:
        """Update rectangle during drag."""
        if self.start_pos:
            self.current_pos = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        """Finalize rectangle selection."""
        if event.button() == Qt.LeftButton and self.start_pos:
            self.current_pos = event.position().toPoint()
            self.result_rect = QRect(self.start_pos, self.current_pos).normalized()
            self.close()

    def keyPressEvent(self, event) -> None:
        """Cancel selection on Esc."""
        if event.key() == Qt.Key_Escape:
            self.cancelled = True
            self.result_rect = None
            self.close()

    def get_result(self) -> Rect | None:
        """Return selected rectangle in logical coordinates (x, y, w, h).

        Returns logical coordinates compatible with existing coordinate
        conversion functions. Use logical_rect_to_physical() to convert
        for capture operations.

        Returns:
            Tuple of (x, y, width, height) in logical coordinates, or None if cancelled.
        """
        if self.cancelled or not self.result_rect:
            return None

        # Qt coordinates are already logical on all platforms
        return (
            self.result_rect.x(),
            self.result_rect.y(),
            self.result_rect.width(),
            self.result_rect.height()
        )


def select_range(parent: QWidget | None = None) -> Rect:
    """Blocks with a fullscreen translucent overlay to select a rectangle.

    Args:
        parent: Parent widget (optional, for Qt application context)

    Returns:
        (x, y, w, h) in logical screen coordinates.

    Raises:
        RuntimeError: If selection was cancelled.
    """
    # Ensure QApplication exists
    app = QApplication.instance()
    if app is None:
        raise RuntimeError("QApplication must be created before select_range()")

    selector = RangeSelector(parent)

    # Use exec() style event loop for blocking behavior
    from PySide6.QtCore import QEventLoop
    loop = QEventLoop()
    selector.destroyed.connect(loop.quit)
    loop.exec()

    rect = selector.get_result()
    if rect is None:
        raise RuntimeError("Range selection cancelled")
    return rect
