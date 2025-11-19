"""Qt entrypoint for GUI auto page capture app.

Minimal Qt skeleton to replace Tkinter. Stage 1: basic window only.
"""

import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Screenshot & PDF X")
        self.resize(640, 720)

        # Central widget with basic layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        # Placeholder label
        label = QLabel("GUI Auto Page Capture - Qt Version")
        label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(label)

        # Add stretch to push content to top
        layout.addStretch()


def main():
    """Entry point for Qt application."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
