"""Qt control panel with grouped settings and aligned rows."""

from __future__ import annotations

from pathlib import Path
from queue import Queue
import time

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QLineEdit, QCheckBox, QComboBox,
    QGroupBox, QRadioButton, QButtonGroup, QMessageBox, QFileDialog
)
from PySide6.QtCore import QTimer

from automation.page_turn import send_key, click_point
from capture.worker import start_worker
from capture.dry_run import run_dry_run
from capture.rect_store import RectStore
from utils.logging import log_event
from storage.settings import load_settings, save_settings, Settings
from utils.status_qt import toast, build_status
from utils.stop_flag_qt import StopFlagQt


PAGE_KEY_OPTIONS = ["right", "pagedown"]


class ControlPanel(QWidget):
    """Main control panel for capture settings and actions."""

    def __init__(self, parent: QWidget | None, project_dir: Path, rect_store: RectStore) -> None:
        super().__init__(parent)
        self.project_dir = project_dir
        self.rect_store = rect_store
        self.stop_flag = StopFlagQt()
        self.queue: Queue = Queue()
        self.capture_start_ts: float | None = None
        self.last_toast_pct: int = -1

        # Load settings
        self.settings = load_settings(project_dir)

        # QTimer for queue polling (will be created when needed)
        self.poll_timer: QTimer | None = None

        # Connect stop signal
        self.stop_flag.stopped.connect(self.on_stopped)

        # Build UI
        self._build_ui()

    def _build_ui(self) -> None:
        """Build the entire UI."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Top action buttons
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(4)

        self.btn_start = QPushButton("開始")
        self.btn_start.clicked.connect(self.on_start)
        actions_layout.addWidget(self.btn_start)

        self.btn_dry_run = QPushButton("ドライラン")
        self.btn_dry_run.clicked.connect(self.on_dry_run)
        actions_layout.addWidget(self.btn_dry_run)

        self.btn_stop = QPushButton("緊急停止")
        self.btn_stop.clicked.connect(self.on_stop)
        actions_layout.addWidget(self.btn_stop)

        self.btn_export = QPushButton("PDFとして保存")
        self.btn_export.clicked.connect(self.on_export)
        actions_layout.addWidget(self.btn_export)

        main_layout.addLayout(actions_layout)

        # Capture settings
        capture_group = QGroupBox("キャプチャ設定")
        capture_layout = QGridLayout()

        capture_layout.addWidget(QLabel("キャプチャ枚数"), 0, 0)
        self.count_edit = QLineEdit(str(self.settings.capture_count))
        self.count_edit.setMaximumWidth(120)
        capture_layout.addWidget(self.count_edit, 0, 1)

        capture_layout.addWidget(QLabel("待機秒"), 1, 0)
        self.wait_edit = QLineEdit(str(self.settings.wait_seconds))
        self.wait_edit.setMaximumWidth(120)
        capture_layout.addWidget(self.wait_edit, 1, 1)

        capture_layout.addWidget(QLabel("リトライ回数 (推奨0-2)"), 1, 2)
        self.retry_edit = QLineEdit(str(self.settings.retry_count))
        self.retry_edit.setMaximumWidth(80)
        capture_layout.addWidget(self.retry_edit, 1, 3)

        capture_layout.addWidget(QLabel("Timeout(秒)"), 2, 0)
        self.timeout_edit = QLineEdit(str(self.settings.capture_timeout))
        self.timeout_edit.setMaximumWidth(120)
        capture_layout.addWidget(self.timeout_edit, 2, 1)

        capture_layout.addWidget(QLabel("Timeout超過で停止。推奨1-2秒"), 2, 2, 1, 2)

        capture_group.setLayout(capture_layout)
        main_layout.addWidget(capture_group)

        # Page turning settings
        page_group = QGroupBox("ページ送り")
        page_layout = QVBoxLayout()

        page_row1 = QHBoxLayout()
        self.radio_key = QRadioButton("キー")
        page_row1.addWidget(self.radio_key)

        self.page_key_combo = QComboBox()
        self.page_key_combo.addItems(PAGE_KEY_OPTIONS)
        self.page_key_combo.setCurrentText(self.settings.page_key)
        page_row1.addWidget(self.page_key_combo)
        page_row1.addStretch()
        page_layout.addLayout(page_row1)

        self.radio_click = QRadioButton("クリック右中央")
        page_layout.addWidget(self.radio_click)

        # Button group for radio buttons
        self.page_mode_group = QButtonGroup()
        self.page_mode_group.addButton(self.radio_key)
        self.page_mode_group.addButton(self.radio_click)

        # Set initial state
        if self.settings.page_mode == "key":
            self.radio_key.setChecked(True)
        else:
            self.radio_click.setChecked(True)

        page_group.setLayout(page_layout)
        main_layout.addWidget(page_group)

        # Click settings
        click_group = QGroupBox("クリック設定")
        click_layout = QGridLayout()

        self.focus_restore_check = QCheckBox("フォーカスを戻す")
        self.focus_restore_check.setChecked(self.settings.focus_restore)
        click_layout.addWidget(self.focus_restore_check, 0, 0, 1, 3)

        click_layout.addWidget(QLabel("クリック座標(論理)"), 1, 0)
        self.click_x_edit = QLineEdit(str(self.settings.click_x))
        self.click_x_edit.setMaximumWidth(100)
        click_layout.addWidget(self.click_x_edit, 1, 1)

        self.click_y_edit = QLineEdit(str(self.settings.click_y))
        self.click_y_edit.setMaximumWidth(100)
        click_layout.addWidget(self.click_y_edit, 1, 2)

        click_group.setLayout(click_layout)
        main_layout.addWidget(click_group)

        # Options
        options_group = QGroupBox("オプション")
        options_layout = QVBoxLayout()

        self.subprocess_check = QCheckBox("サブプロセスキャプチャ")
        self.subprocess_check.setChecked(self.settings.use_subprocess)
        options_layout.addWidget(self.subprocess_check)

        options_group.setLayout(options_layout)
        main_layout.addWidget(options_group)

        # Status label
        self.status_label = QLabel("Status: idle")
        main_layout.addWidget(self.status_label)

        # Log button
        self.btn_show_log = QPushButton("ログを表示")
        self.btn_show_log.clicked.connect(self.on_show_log)
        main_layout.addWidget(self.btn_show_log)

        # Add stretch to push everything to top
        main_layout.addStretch()

    def _persist_settings(self) -> None:
        """Save current UI values to settings."""
        # Get page mode
        page_mode = "key" if self.radio_key.isChecked() else "click"

        self.settings = Settings(
            capture_count=int(self.count_edit.text() or "10"),
            wait_seconds=float(self.wait_edit.text() or "2.0"),
            page_mode=page_mode,
            page_key=self.page_key_combo.currentText(),
            click_x=int(self.click_x_edit.text() or "0"),
            click_y=int(self.click_y_edit.text() or "0"),
            focus_restore=self.focus_restore_check.isChecked(),
            use_subprocess=self.subprocess_check.isChecked(),
            capture_timeout=float(self.timeout_edit.text() or "1.5"),
            retry_count=max(0, int(self.retry_edit.text() or "0")),
        )
        save_settings(self.project_dir, self.settings)

    def on_dry_run(self) -> None:
        """Run a dry-run capture test."""
        if not self._ensure_ready():
            return

        try:
            rect = self.rect_store.get_physical()
        except Exception as exc:
            QMessageBox.critical(self, "Range", str(exc))
            return

        self._persist_settings()
        ok, path, is_black = run_dry_run(self.project_dir, rect)

        if not ok:
            self.status_label.setText("Dry-run failed")
            toast(self, "Dry-run failed", level="error")
            return

        msg = "Dry-run OK" + (" (black?)" if is_black else "")
        self.status_label.setText(msg)
        toast(self, msg, level="info")

    def on_start(self) -> None:
        """Start capture process."""
        self.stop_flag.reset()

        if not self._ensure_ready():
            return

        count = int(self.count_edit.text() or "10")
        wait = float(self.wait_edit.text() or "2.0")

        if count <= 0:
            QMessageBox.critical(self, "Count", "枚数は1以上にしてください")
            return

        try:
            rect = self.rect_store.get_physical()
        except Exception as exc:
            QMessageBox.critical(self, "Range", str(exc))
            return

        self._persist_settings()
        scale = self.rect_store.get_scale()
        log_event(self.project_dir, "info", "Start capture", f"count={count}, wait={wait}, scale={scale.logical_to_physical}")
        self.capture_start_ts = time.monotonic()
        self.last_toast_pct = -1

        def page_action():
            if self.radio_click.isChecked():
                if self.focus_restore_check.isChecked():
                    click_point((rect[0] + rect[2] // 2, rect[1] + rect[3] // 2))
                x = rect[0] + rect[2] - int(rect[2] * 0.1) if not int(self.click_x_edit.text() or "0") else int(int(self.click_x_edit.text()) * scale.logical_to_physical)
                y = rect[1] + rect[3] // 2 if not int(self.click_y_edit.text() or "0") else int(int(self.click_y_edit.text()) * scale.logical_to_physical)
                click_point((x, y))
            else:
                send_key(self.page_key_combo.currentText())

        def capture_func_thread(r, dest, stop_flag):
            import mss
            from PIL import Image
            monitor = {"top": r[1], "left": r[0], "width": r[2], "height": r[3]}
            with mss.mss() as sct:
                shot = sct.grab(monitor)
                if stop_flag.is_set():
                    return
                img = Image.frombytes("RGB", shot.size, shot.rgb)
                if stop_flag.is_set():
                    return
                img.save(dest)

        def capture_func_proc(r, dest):
            from capture.proc_capture import capture_rect
            capture_rect(r, dest)

        start_worker(
            self.project_dir,
            "page_%04d.png",
            rect,
            count,
            wait,
            page_action,
            capture_func_thread,
            capture_func_proc,
            self.queue,
            self.stop_flag,
            use_subprocess=self.subprocess_check.isChecked(),
            capture_timeout=max(0.5, float(self.timeout_edit.text() or "1.5")),
            retry_count=max(0, int(self.retry_edit.text() or "0")),
        )

        self.status_label.setText(build_status("Capturing…", 0, count, self.capture_start_ts))
        self.poll_queue()

    def on_stop(self) -> None:
        """Emergency stop."""
        self.stop_flag.stop()
        self.status_label.setText("Stopped")
        toast(self, "停止しました", level="warning")

    def on_stopped(self) -> None:
        """Handle stopped signal (from StopFlagQt)."""
        # Stop the polling timer if running
        if self.poll_timer and self.poll_timer.isActive():
            self.poll_timer.stop()

    def on_export(self) -> None:
        """Export captured images to PDF."""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "PDFとして保存",
            "",
            "PDF Files (*.pdf)"
        )

        if not path:
            return

        pdf_path = Path(path)
        images = sorted(self.project_dir.glob("page_*.png"))

        if not images:
            QMessageBox.warning(self, "PDF", "PNGが見つかりません")
            toast(self, "PNGがありません", level="warning")
            return

        reply = QMessageBox.question(
            self,
            "PDF",
            "省サイズモード(JPEG変換)を使用しますか？",
            QMessageBox.Yes | QMessageBox.No
        )

        use_jpeg = (reply == QMessageBox.Yes)
        quality = 90 if use_jpeg else None

        try:
            from storage.pdf_export import export_pdf
            export_pdf(images, pdf_path, jpeg_quality=quality)
            QMessageBox.information(self, "PDF", f"保存しました: {pdf_path}")
            log_event(self.project_dir, "info", "PDF exported", str(pdf_path))
            toast(self, f"PDF出力完了: {pdf_path.name}", level="info")
        except Exception as exc:
            QMessageBox.critical(self, "PDF", str(exc))
            toast(self, f"PDF出力失敗: {exc}", level="error")

    def poll_queue(self) -> None:
        """Poll the worker queue for progress updates."""
        while not self.queue.empty():
            item = self.queue.get()
            kind = item[0]

            if kind == "progress":
                _, idx = item
                total = int(self.count_edit.text() or "10")
                self.status_label.setText(build_status("Capturing…", idx, total, self.capture_start_ts))

            elif kind == "error":
                _, idx, msg = item
                self.status_label.setText(f"Error at {idx}: {msg}")
                self.stop_flag.stop()
                toast(self, f"Error at {idx}: {msg}", level="error")

            elif kind == "done":
                total = int(self.count_edit.text() or "10")
                self.status_label.setText(f"Completed ({total} files)")
                self.stop_flag.stop()
                toast(self, "Capture completed", level="info")

        # Continue polling if not stopped
        if not self.stop_flag.is_set():
            if not self.poll_timer:
                self.poll_timer = QTimer(self)
                self.poll_timer.timeout.connect(self.poll_queue)
            if not self.poll_timer.isActive():
                self.poll_timer.start(100)  # Poll every 100ms
        else:
            if self.poll_timer and self.poll_timer.isActive():
                self.poll_timer.stop()

    def on_show_log(self) -> None:
        """Show log viewer (placeholder for now)."""
        QMessageBox.information(
            self,
            "ログ",
            "ログビューア機能は Stage 4 で実装されます"
        )

    def _ensure_ready(self) -> bool:
        """Check if range is set (guards implementation placeholder)."""
        if self.rect_store.logical is None:
            QMessageBox.warning(self, "Range", "キャプチャ範囲を先に指定してください")
            return False
        return True
