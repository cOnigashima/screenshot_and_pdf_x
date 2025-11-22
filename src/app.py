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
    QPushButton, QGroupBox, QHBoxLayout, QFileDialog
)
from PySide6.QtGui import QGuiApplication
from PySide6.QtCore import QPoint
from pathlib import Path

from gui.control_panel import ControlPanel
from capture.rect_store import RectStore
from utils.scale import ScaleInfo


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

        # Click position (logical coordinates)
        self.click_pos: tuple[int, int] | None = None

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

        # Project directory selection section
        dir_group = QGroupBox("Step 0: 保存先を選択")
        dir_layout = QHBoxLayout()

        self.dir_button = QPushButton("📁 保存先を選択")
        self.dir_button.clicked.connect(self.on_select_dir)
        dir_layout.addWidget(self.dir_button)

        self.dir_label = QLabel(f"保存先: {self.project_dir}")
        self.dir_label.setStyleSheet("color: #4a9eff;")
        dir_layout.addWidget(self.dir_label)
        dir_layout.addStretch()

        dir_group.setLayout(dir_layout)
        layout.addWidget(dir_group)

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

        # Click position selection section
        click_group = QGroupBox("Step 1.5: クリック位置を指定（オプション）")
        click_layout = QHBoxLayout()

        self.click_button = QPushButton("② クリック位置を指定")
        self.click_button.clicked.connect(self.on_click_pos)
        click_layout.addWidget(self.click_button)

        self.click_label = QLabel("クリック位置: デフォルト（右中央）")
        self.click_label.setStyleSheet("color: #aaa;")
        click_layout.addWidget(self.click_label)
        click_layout.addStretch()

        click_group.setLayout(click_layout)
        layout.addWidget(click_group)

        # Step 2 label
        step2_label = QLabel("Step 2: 下のボタンでドライラン/開始")
        step2_label.setStyleSheet("color: #aaa;")
        layout.addWidget(step2_label)

        # Control panel
        self.panel = ControlPanel(self, self.project_dir, self.rect_store)
        layout.addWidget(self.panel)

    def on_select_dir(self) -> None:
        """Select project directory for saving screenshots."""
        from PySide6.QtWidgets import QMessageBox

        selected_dir = QFileDialog.getExistingDirectory(
            self,
            "保存先フォルダを選択",
            str(self.project_dir.parent),
            QFileDialog.ShowDirsOnly
        )

        if selected_dir:
            self.project_dir = Path(selected_dir)
            self.project_dir.mkdir(exist_ok=True)
            self.dir_label.setText(f"保存先: {self.project_dir}")

            # Update control panel's project_dir
            self.panel.project_dir = self.project_dir

            QMessageBox.information(self, "保存先", f"保存先を変更しました:\n{self.project_dir}")

    def on_range(self) -> None:
        """Range selection."""
        from gui.range_selector import select_range
        from PySide6.QtWidgets import QMessageBox
        try:
            print("[DEBUG] Starting range selection...")
            logical_rect = select_range(self)
            print(f"[DEBUG] Selected rect: {logical_rect}")

            scale, screen_logical_geo, screen_native_geo, screen_name = self._resolve_screen_info(logical_rect)
            print(f"[DEBUG] Detected scale: {scale} from {screen_name}")

            # Store in rect_store
            self.rect_store.set_logical(
                logical_rect,
                scale,
                screen_logical_geometry=screen_logical_geo,
                screen_native_geometry=screen_native_geo,
                screen_name=screen_name,
            )
            print(f"[DEBUG] Stored in rect_store")

            # Update label
            x, y, w, h = logical_rect
            self.range_label.setText(f"現在の範囲: {w}x{h} @ ({x}, {y})")
            self.range_label.setStyleSheet("color: #4a9eff;")
            print(f"[DEBUG] Updated UI label")

        except RuntimeError as e:
            # Cancelled
            print(f"[DEBUG] Selection cancelled: {e}")
            QMessageBox.information(self, "範囲選択", str(e))
        except Exception as e:
            # Other errors
            print(f"[DEBUG] Error occurred: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "エラー", f"範囲選択エラー: {str(e)}")

    def on_click_pos(self) -> None:
        """Select click position."""
        from gui.click_selector import select_click_position
        from PySide6.QtWidgets import QMessageBox

        try:
            logical_point = select_click_position(self)
            self.click_pos = logical_point

            # Update label
            x, y = logical_point
            self.click_label.setText(f"クリック位置: ({x}, {y})")
            self.click_label.setStyleSheet("color: #4a9eff;")

            # Update control panel's click coordinates
            if hasattr(self.panel, 'click_x_edit') and hasattr(self.panel, 'click_y_edit'):
                self.panel.click_x_edit.setText(str(x))
                self.panel.click_y_edit.setText(str(y))

        except RuntimeError as e:
            # Cancelled
            QMessageBox.information(self, "クリック位置選択", str(e))
        except Exception as e:
            # Other errors
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "エラー", f"クリック位置選択エラー: {str(e)}")

    def on_help(self) -> None:
        """Show help dialog."""
        from gui.help import show_help
        show_help(self)

    def _resolve_screen_info(self, rect: tuple[int, int, int, int]):
        """Determine screen metadata for a logical rectangle."""
        center = QPoint(int(rect[0] + rect[2] / 2), int(rect[1] + rect[3] / 2))
        screen = QGuiApplication.screenAt(center)
        if screen is None and self.windowHandle() is not None:
            screen = self.windowHandle().screen()
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            raise RuntimeError("スクリーン情報を取得できませんでした")

        ratio = screen.devicePixelRatio() or 1.0
        if ratio <= 0:
            ratio = 1.0
        scale = ScaleInfo(logical_to_physical=ratio, physical_to_logical=1.0 / ratio)

        logical_geo = screen.geometry()
        logical_tuple = (
            logical_geo.x(), logical_geo.y(), logical_geo.width(), logical_geo.height()
        )
        # Calculate physical geometry from logical * ratio
        native_tuple = (
            int(logical_geo.x() * ratio),
            int(logical_geo.y() * ratio),
            int(logical_geo.width() * ratio),
            int(logical_geo.height() * ratio)
        )

        return scale, logical_tuple, native_tuple, screen.name()


def main():
    """Entry point for Qt application."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
