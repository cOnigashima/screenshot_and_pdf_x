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

    def __init__(self, parent: QWidget | None = None, virtual_geometry: QRect | None = None) -> None:
        super().__init__(None, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.CrossCursor)

        # Virtual desktop geometry so we can cover all monitors without using macOS native
        # full-screen (which would spawn a new Space). Allow injection for tests.
        self.virtual_geometry = virtual_geometry or self._compute_virtual_geometry()
        self.setGeometry(self.virtual_geometry)

        # Drag state (local + global for multi-monitor support)
        self.start_pos: QPoint | None = None
        self.current_pos: QPoint | None = None
        self.start_pos_global: QPoint | None = None
        self.current_pos_global: QPoint | None = None
        self.result_rect_local: QRect | None = None
        self.result_rect_global: QRect | None = None
        self.cancelled = False

        # Scale info for display
        try:
            scale = detect_scale_qt(self)
            self.scale_text = f"scale ≈ {scale.logical_to_physical:.2f}x"
        except Exception:
            self.scale_text = "scale n/a"

        self.show()
        self.raise_()
        self.activateWindow()

    def _compute_virtual_geometry(self) -> QRect:
        screens = QApplication.instance().screens()
        if not screens:
            # Fallback to a default rect if Qt failed to enumerate screens
            return QRect(0, 0, 1, 1)
        virtual_rect = screens[0].geometry()
        for screen in screens[1:]:
            virtual_rect = virtual_rect.united(screen.geometry())
        return virtual_rect

    def paintEvent(self, event) -> None:
        """Draw translucent overlay, rectangle, crosshair, and instruction text."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Semi-transparent dimming background so the user can still view the live screen
        overlay_color = QColor(6, 7, 9, 150)
        painter.fillRect(self.rect(), overlay_color)

        # Clear the inside of the selection while dragging so the real screen shows through
        if self.start_pos and self.current_pos:
            rect = QRect(self.start_pos, self.current_pos).normalized()
            painter.save()
            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(rect, QColor(0, 0, 0, 0))
            painter.restore()

        # Instruction text (top-left) with shadow for visibility
        painter.setFont(QFont("Helvetica", 14, QFont.Bold))
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(13, 25, "ドラッグで範囲指定、Escでキャンセル")
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(12, 24, "ドラッグで範囲指定、Escでキャンセル")

        painter.setFont(QFont("Helvetica", 11))
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(15, 49, self.scale_text)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(14, 48, self.scale_text)

        # Draw rectangle if dragging
        if self.start_pos and self.current_pos:
            rect = QRect(self.start_pos, self.current_pos).normalized()

            painter.setPen(QPen(QColor(255, 68, 68), 3))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(rect)

            pen = QPen(QColor(255, 255, 255))
            pen.setStyle(Qt.DashLine)
            pen.setDashPattern([4, 2])
            painter.setPen(pen)

            painter.drawLine(0, self.current_pos.y(), self.width(), self.current_pos.y())
            painter.drawLine(self.current_pos.x(), 0, self.current_pos.x(), self.height())

    def mousePressEvent(self, event) -> None:
        """Start drag selection."""
        if event.button() == Qt.LeftButton:
            pos_local = event.position().toPoint()
            pos_global = event.globalPosition().toPoint()
            self.start_pos = pos_local
            self.current_pos = pos_local
            self.start_pos_global = pos_global
            self.current_pos_global = pos_global
            self.update()

    def mouseMoveEvent(self, event) -> None:
        """Update rectangle during drag."""
        if self.start_pos:
            self.current_pos = event.position().toPoint()
            self.current_pos_global = event.globalPosition().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        """Finalize rectangle selection."""
        if event.button() == Qt.LeftButton and self.start_pos:
            self.current_pos = event.position().toPoint()
            self.current_pos_global = event.globalPosition().toPoint()
            self.result_rect_local = QRect(self.start_pos, self.current_pos).normalized()
            self.result_rect_global = QRect(self.start_pos_global, self.current_pos_global).normalized()
            self.close()

    def keyPressEvent(self, event) -> None:
        """Cancel selection on Esc."""
        if event.key() == Qt.Key_Escape:
            self.cancelled = True
            self.result_rect_local = None
            self.result_rect_global = None
            self.close()

    def get_result(self) -> Rect | None:
        """Return selected rectangle in logical coordinates (x, y, w, h).

        Returns logical coordinates compatible with existing coordinate
        conversion functions. Use logical_rect_to_physical() to convert
        for capture operations.

        Returns:
            Tuple of (x, y, width, height) in logical coordinates, or None if cancelled.
        """
        if self.cancelled or not self.result_rect_global:
            return None

        # Qt coordinates (global) are already logical on all platforms
        return (
            self.result_rect_global.x(),
            self.result_rect_global.y(),
            self.result_rect_global.width(),
            self.result_rect_global.height()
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
