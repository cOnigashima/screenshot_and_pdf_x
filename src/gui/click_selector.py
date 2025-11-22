"""Qt click position selector overlay."""

from __future__ import annotations

from typing import Tuple
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QPainter, QPen, QColor, QFont

from utils.scale_qt import detect_scale_qt

Point = Tuple[int, int]


class ClickSelector(QWidget):
    """Fullscreen overlay for selecting a click position.

    Returns logical coordinates compatible with existing coordinate conversion.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(None, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.CrossCursor)

        # Compute virtual geometry to cover all screens
        screens = QApplication.instance().screens()
        if not screens:
            self.virtual_geometry = QRect(0, 0, 1920, 1080)
        else:
            virtual_rect = screens[0].geometry()
            for screen in screens[1:]:
                virtual_rect = virtual_rect.united(screen.geometry())
            self.virtual_geometry = virtual_rect

        self.setGeometry(self.virtual_geometry)

        # Click state
        self.click_pos: QPoint | None = None
        self.result_point: QPoint | None = None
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

    def paintEvent(self, event) -> None:
        """Draw translucent overlay, crosshair, and instruction text."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Semi-transparent dimming background so the user can still view the live screen
        overlay_color = QColor(6, 7, 9, 150)
        painter.fillRect(self.rect(), overlay_color)

        # Instruction text (top-left) with shadow for visibility
        painter.setFont(QFont("Helvetica", 14, QFont.Bold))
        # Shadow
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(13, 25, "クリック位置を選択、Escでキャンセル")
        # Main text
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(12, 24, "クリック位置を選択、Escでキャンセル")

        painter.setFont(QFont("Helvetica", 11))
        # Shadow
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(15, 49, self.scale_text)
        # Main text
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(14, 48, self.scale_text)

        # Draw crosshair at current cursor position
        if self.click_pos:
            # Clear a small area around cursor to see through to the actual screen
            painter.save()
            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(
                self.click_pos.x() - 40,
                self.click_pos.y() - 40,
                80, 80,
                QColor(0, 0, 0, 0)
            )
            painter.restore()

            # Draw red crosshair
            pen = QPen(QColor(255, 68, 68))
            pen.setWidth(2)
            painter.setPen(pen)

            # Draw crosshair lines
            painter.drawLine(self.click_pos.x() - 30, self.click_pos.y(), self.click_pos.x() + 30, self.click_pos.y())
            painter.drawLine(self.click_pos.x(), self.click_pos.y() - 30, self.click_pos.x(), self.click_pos.y() + 30)

            # Draw circle around the point
            painter.drawEllipse(self.click_pos, 10, 10)

    def mouseMoveEvent(self, event) -> None:
        """Update crosshair position during mouse move."""
        self.click_pos = event.position().toPoint()
        self.update()

    def mousePressEvent(self, event) -> None:
        """Select click position."""
        if event.button() == Qt.LeftButton:
            self.result_point = event.position().toPoint()
            self.close()

    def keyPressEvent(self, event) -> None:
        """Cancel selection on Esc."""
        if event.key() == Qt.Key_Escape:
            self.cancelled = True
            self.result_point = None
            self.close()

    def get_result(self) -> Point | None:
        """Return selected point in logical coordinates (x, y).

        Returns logical coordinates compatible with existing coordinate
        conversion functions.

        Returns:
            Tuple of (x, y) in logical coordinates, or None if cancelled.
        """
        if self.cancelled or not self.result_point:
            return None

        # Qt coordinates are already logical on all platforms
        return (self.result_point.x(), self.result_point.y())


def select_click_position(parent: QWidget | None = None) -> Point:
    """Blocks with a fullscreen overlay to select a click position.

    Args:
        parent: Parent widget (optional, for Qt application context)

    Returns:
        (x, y) in logical screen coordinates.

    Raises:
        RuntimeError: If selection was cancelled.
    """
    # Ensure QApplication exists
    app = QApplication.instance()
    if app is None:
        raise RuntimeError("QApplication must be created before select_click_position()")

    selector = ClickSelector(parent)

    # Use exec() style event loop for blocking behavior
    from PySide6.QtCore import QEventLoop
    loop = QEventLoop()
    selector.destroyed.connect(loop.quit)
    loop.exec()

    point = selector.get_result()
    if point is None:
        raise RuntimeError("Click position selection cancelled")
    return point
