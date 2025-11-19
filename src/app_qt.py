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

        # Header
        header = QLabel("GUI Auto Page Capture")
        header.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(header)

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
        """Range selection (placeholder for Stage 3)."""
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(
            self,
            "範囲選択",
            "範囲選択機能は Stage 3 で実装されます"
        )


def main():
    """Entry point for Qt application."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
