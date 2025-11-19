"""Qt status/notification helpers: toast UI and ETA formatting."""

from __future__ import annotations

import time
from typing import Optional

from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QFrame
from PySide6.QtCore import Qt, QTimer


def toast(parent: QWidget, message: str, duration_ms: int = 2000, level: str = "info", max_width: int = 320) -> None:
    """Show a temporary toast notification.

    Args:
        parent: Parent widget
        message: Message to display
        duration_ms: How long to show the toast
        level: 'info', 'warning', or 'error'
        max_width: Maximum width of the toast
    """
    # Create toast widget
    toast_widget = QFrame(parent)
    toast_widget.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
    toast_widget.setAttribute(Qt.WA_TranslucentBackground)

    # Set background color based on level
    colors = {
        "info": "#eef",
        "warning": "#ffe7b3",
        "error": "#ffcccc",
    }
    bg = colors.get(level, "#eef")

    toast_widget.setStyleSheet(f"""
        QFrame {{
            background-color: {bg};
            border: 1px solid #999;
            border-radius: 4px;
        }}
    """)

    # Layout with message
    layout = QVBoxLayout(toast_widget)
    layout.setContentsMargins(10, 6, 10, 6)

    label = QLabel(message)
    label.setWordWrap(True)
    label.setMaximumWidth(max_width)
    layout.addWidget(label)

    # Position at bottom-right of parent
    parent_rect = parent.rect()
    toast_widget.adjustSize()
    x = parent.mapToGlobal(parent_rect.bottomRight()).x() - toast_widget.width() - 20
    y = parent.mapToGlobal(parent_rect.bottomRight()).y() - toast_widget.height() - 80

    toast_widget.move(x, y)
    toast_widget.show()

    # Auto-close after duration
    QTimer.singleShot(duration_ms, toast_widget.deleteLater)


def format_eta(elapsed: float, done: int, total: int) -> Optional[float]:
    """Return estimated remaining seconds (float) or None if not computable."""
    if done <= 0 or total <= 0 or done > total or elapsed < 0:
        return None
    rate = elapsed / done
    remaining = total - done
    return remaining * rate


def build_status(prefix: str, done: int, total: int, start_ts: Optional[float]) -> str:
    """Compose status string with optional ETA."""
    base = f"{prefix} ({done} / {total})"
    if start_ts is None:
        return base
    elapsed = max(0.0, time.monotonic() - start_ts)
    eta = format_eta(elapsed, done, total)
    if eta is None:
        return base
    eta_disp = max(0.1, round(eta, 1))
    return f"{base} ETA ~{eta_disp}s"
