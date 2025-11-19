"""Qt status/notification helpers: toast UI, ETA formatting, and log viewer."""

from __future__ import annotations

import time
from typing import Optional, List, Tuple
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QFrame, QDialog, QHBoxLayout,
    QLineEdit, QCheckBox, QComboBox, QPushButton, QTextEdit, QMessageBox
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextCharFormat, QColor, QTextCursor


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


def filter_and_color_log(
    content: str,
    filt: str,
    levels: Optional[List[str]] = None,
    use_regex: bool = False,
) -> Tuple[str, List[Tuple[int, str]]]:
    """Filter lines and produce level/filt tags.

    - filt: substring or regex (case-insensitive) if use_regex=True
    - levels: list of levels to include (e.g., ["ERROR","WARNING"]). None=all.
    Returns: (filtered_content, [(line_no, tag)]) where tag in {ERROR, WARNING, INFO, FILT}.
    """
    import re

    filt_lower = (filt or "").lower().strip()
    filt_re = re.compile(filt, re.IGNORECASE) if use_regex and filt_lower else None
    want_levels = set(levels) if levels else {"ERROR", "WARNING", "INFO"}
    tags: List[Tuple[int, str]] = []
    out_lines: List[str] = []
    for line in content.splitlines():
        level_tag = None
        if "[ERROR]" in line:
            level_tag = "ERROR"
        elif "[WARNING]" in line:
            level_tag = "WARNING"
        elif "[INFO]" in line:
            level_tag = "INFO"
        if level_tag and level_tag not in want_levels:
            continue

        include = True
        if filt_lower:
            if filt_re:
                include = bool(filt_re.search(line))
            else:
                include = filt_lower in line.lower()
        if include:
            out_lines.append(line)
            line_no = len(out_lines)
            if level_tag:
                tags.append((line_no, level_tag))
            if filt_lower and ((filt_re and filt_re.search(line)) or (not filt_re and filt_lower in line.lower())):
                tags.append((line_no, "FILT"))
    return "\n".join(out_lines), tags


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


def show_log_viewer(parent: QWidget | None, project_dir: Path) -> None:
    """Show log viewer dialog with filters and auto-follow.

    Args:
        parent: Parent widget
        project_dir: Project directory containing logs/app.log
    """
    log_file = project_dir / "logs" / "app.log"

    if not log_file.exists():
        QMessageBox.information(parent, "ログ", "ログがまだありません")
        return

    # Create dialog
    dialog = QDialog(parent)
    dialog.setWindowTitle("Log Viewer")
    dialog.resize(900, 600)

    layout = QVBoxLayout(dialog)

    # Control row 1: Search filter
    control_row1 = QHBoxLayout()

    control_row1.addWidget(QLabel("検索"))

    filter_edit = QLineEdit()
    filter_edit.setPlaceholderText("Filter text...")
    control_row1.addWidget(filter_edit)

    regex_check = QCheckBox("Regex")
    control_row1.addWidget(regex_check)

    control_row1.addWidget(QLabel("Level"))

    level_combo = QComboBox()
    level_combo.addItems(["ALL", "INFO", "WARNING", "ERROR"])
    control_row1.addWidget(level_combo)

    apply_button = QPushButton("適用")
    control_row1.addWidget(apply_button)

    auto_follow_check = QCheckBox("自動追従")
    control_row1.addWidget(auto_follow_check)

    control_row1.addStretch()

    layout.addLayout(control_row1)

    # Text display
    text_edit = QTextEdit()
    text_edit.setReadOnly(True)
    text_edit.setFontFamily("Courier")
    layout.addWidget(text_edit)

    # Button row
    button_row = QHBoxLayout()

    refresh_button = QPushButton("更新")
    button_row.addWidget(refresh_button)

    button_row.addStretch()

    close_button = QPushButton("閉じる")
    close_button.clicked.connect(dialog.accept)
    button_row.addWidget(close_button)

    layout.addLayout(button_row)

    # Load log function
    def load_log() -> None:
        try:
            # Read last 12000 characters
            content = log_file.read_text()[-12000:]
        except Exception as exc:
            content = f"Failed to read log: {exc}"

        # Apply filter
        from utils.status import filter_and_color_log

        levels = None if level_combo.currentText() == "ALL" else [level_combo.currentText()]
        content_filtered, tags = filter_and_color_log(
            content,
            filter_edit.text(),
            levels=levels,
            use_regex=regex_check.isChecked()
        )

        # Display text
        text_edit.clear()
        text_edit.setPlainText(content_filtered)

        # Apply color formatting
        cursor = text_edit.textCursor()
        error_format = QTextCharFormat()
        error_format.setForeground(QColor("red"))

        warning_format = QTextCharFormat()
        warning_format.setForeground(QColor("orange"))

        info_format = QTextCharFormat()
        info_format.setForeground(QColor("black"))

        filt_format = QTextCharFormat()
        filt_format.setBackground(QColor("#fff6b3"))

        # Apply tags
        for line_no, tag in tags:
            # Move cursor to line
            cursor.movePosition(QTextCursor.Start)
            for _ in range(line_no - 1):
                cursor.movePosition(QTextCursor.Down)

            # Select line
            cursor.movePosition(QTextCursor.StartOfLine)
            cursor.movePosition(QTextCursor.EndOfLine, QTextCursor.KeepAnchor)

            # Apply format
            if tag == "ERROR":
                cursor.mergeCharFormat(error_format)
            elif tag == "WARNING":
                cursor.mergeCharFormat(warning_format)
            elif tag == "INFO":
                cursor.mergeCharFormat(info_format)
            elif tag == "FILT":
                cursor.mergeCharFormat(filt_format)

        # Scroll to bottom
        text_edit.moveCursor(QTextCursor.End)

    # Auto-follow timer
    auto_follow_timer = QTimer(dialog)
    auto_follow_timer.setInterval(1000)  # 1 second

    def on_auto_follow_changed():
        if auto_follow_check.isChecked():
            auto_follow_timer.start()
        else:
            auto_follow_timer.stop()

    auto_follow_timer.timeout.connect(load_log)
    auto_follow_check.stateChanged.connect(on_auto_follow_changed)

    # Connect buttons
    apply_button.clicked.connect(load_log)
    refresh_button.clicked.connect(load_log)

    # Initial load
    load_log()

    # Show dialog
    dialog.exec()
