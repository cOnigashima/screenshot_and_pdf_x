"""Qt entrypoint for GUI auto page capture app.

Minimal Qt skeleton to replace Tkinter. Stage 1: basic window only.
"""

import sys
import platform
import multiprocessing

# CRITICAL: Set multiprocessing start method to 'spawn' on macOS before any Qt imports
# This prevents fork-related crashes when using subprocess capture with Qt
if platform.system() == "Darwin":
    multiprocessing.set_start_method('spawn', force=True)

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel,
    QPushButton, QGroupBox, QHBoxLayout
)
from pathlib import Path

from gui.control_panel_qt import ControlPanel
from capture.rect_store import RectStore


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Screenshot & PDF X")
        self.resize(640, 720)

        # Setup project directory
        self.project_dir = Path.cwd() / "_tmp_project"
        self.project_dir.mkdir(exist_ok=True)

        # Setup rect store
        self.rect_store = RectStore()

        # Central widget with basic layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(10, 10, 10, 10)

        # Header with help button
        header_layout = QHBoxLayout()

        header = QLabel("GUI Auto Page Capture")
        header.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(header)

        header_layout.addStretch()

        help_button = QPushButton("ヘルプ")
        help_button.clicked.connect(self.on_help)
        header_layout.addWidget(help_button)

        layout.addLayout(header_layout)

        # Range selection section (placeholder for Stage 3)
        range_group = QGroupBox("Step 1: キャプチャ範囲を指定")
        range_layout = QHBoxLayout()

        self.range_button = QPushButton("① キャプチャ範囲を指定")
        self.range_button.clicked.connect(self.on_range)
        range_layout.addWidget(self.range_button)

        self.range_label = QLabel("現在の範囲: 未設定")
        self.range_label.setStyleSheet("color: #ff6b6b;")
        range_layout.addWidget(self.range_label)
        range_layout.addStretch()

        range_group.setLayout(range_layout)
        layout.addWidget(range_group)

        # Step 2 label
        step2_label = QLabel("Step 2: 下のボタンでドライラン/開始")
        step2_label.setStyleSheet("color: #aaa;")
        layout.addWidget(step2_label)

        # Control panel
        self.panel = ControlPanel(self, self.project_dir, self.rect_store)
        layout.addWidget(self.panel)

    def on_range(self) -> None:
        """Range selection."""
        from gui.range_selector_qt import select_range
        from PySide6.QtWidgets import QMessageBox
        from utils.scale_qt import detect_scale_qt

        try:
            logical_rect = select_range(self)
            scale = detect_scale_qt(self)

            # Store in rect_store
            self.rect_store.set_logical(logical_rect, scale)

            # Update label
            x, y, w, h = logical_rect
            self.range_label.setText(f"現在の範囲: {w}x{h} @ ({x}, {y})")
            self.range_label.setStyleSheet("color: #4a9eff;")

        except RuntimeError as e:
            # Cancelled
            QMessageBox.information(self, "範囲選択", str(e))

    def on_help(self) -> None:
        """Show help dialog."""
        from gui.help_qt import show_help
        show_help(self)


def main():
    """Entry point for Qt application."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
