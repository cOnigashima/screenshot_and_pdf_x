"""Qt control panel with grouped settings and aligned rows."""

from __future__ import annotations

from pathlib import Path
from queue import Queue
import time
from datetime import datetime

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
from utils.status import toast, build_status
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

        # Current run directory (created per capture session)
        self.current_run_dir: Path | None = None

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

        # Status + log row just below the action buttons
        status_row = QHBoxLayout()
        status_row.setSpacing(8)

        self.status_label = QLabel("Status: idle")
        status_row.addWidget(self.status_label)

        status_row.addStretch()

        self.btn_show_log = QPushButton("ログを表示")
        self.btn_show_log.clicked.connect(self.on_show_log)
        status_row.addWidget(self.btn_show_log)

        main_layout.addLayout(status_row)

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

        # Click option first (recommended)
        self.radio_click = QRadioButton("クリック右中央")
        page_layout.addWidget(self.radio_click)

        # Key option second
        page_row1 = QHBoxLayout()
        self.radio_key = QRadioButton("キー")
        page_row1.addWidget(self.radio_key)

        self.page_key_combo = QComboBox()
        self.page_key_combo.addItems(PAGE_KEY_OPTIONS)
        self.page_key_combo.setCurrentText(self.settings.page_key)
        page_row1.addWidget(self.page_key_combo)
        page_row1.addStretch()
        page_layout.addLayout(page_row1)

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

        focus_row = QHBoxLayout()
        self.focus_restore_check = QCheckBox("フォーカスを戻す")
        self.focus_restore_check.setChecked(self.settings.focus_restore)
        focus_row.addWidget(self.focus_restore_check)

        focus_help_btn = QPushButton("？")
        focus_help_btn.setMaximumWidth(30)
        focus_help_btn.clicked.connect(lambda: self._show_help(
            "フォーカスを戻す",
            "キャプチャ前にキャプチャ範囲の中央をクリックしてフォーカスを戻します。\n\n"
            "ウィンドウがバックグラウンドになっている場合に有効です。"
        ))
        focus_row.addWidget(focus_help_btn)
        focus_row.addStretch()

        click_layout.addLayout(focus_row, 0, 0, 1, 3)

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

        subprocess_row = QHBoxLayout()
        self.subprocess_check = QCheckBox("サブプロセスキャプチャ")
        self.subprocess_check.setChecked(self.settings.use_subprocess)
        subprocess_row.addWidget(self.subprocess_check)

        subprocess_help_btn = QPushButton("？")
        subprocess_help_btn.setMaximumWidth(30)
        subprocess_help_btn.clicked.connect(lambda: self._show_help(
            "サブプロセスキャプチャ",
            "スクリーンショットを別プロセスで実行します。\n\n"
            "タイムアウト検出が可能で安定性が向上しますが、少し遅くなります。\n\n"
            "通常のキャプチャで問題がある場合に有効にしてください。"
        ))
        subprocess_row.addWidget(subprocess_help_btn)
        subprocess_row.addStretch()

        options_layout.addLayout(subprocess_row)

        options_group.setLayout(options_layout)
        main_layout.addWidget(options_group)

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
            rect_logical = self.rect_store.get_logical()
            rect_physical = self.rect_store.get_physical()
            scale = self.rect_store.get_scale()
        except Exception as exc:
            QMessageBox.critical(self, "Range", str(exc))
            return

        self._persist_settings()

        # Create dedicated dry_run directory
        dry_run_dir = self.project_dir / "_dry_run"
        dry_run_dir.mkdir(exist_ok=True)

        # DEBUG: Log both coordinate systems
        log_event(self.project_dir, "debug", "Dry-run coords",
                  f"logical={rect_logical}, physical={rect_physical}, scale={scale.logical_to_physical}")

        # Use logical coordinates for mss.grab() (confirmed working on macOS Qt)
        ok, path, is_black = run_dry_run(dry_run_dir, rect_logical)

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
            # Separate logical coordinates (for mss.grab()) and physical coordinates (for pyautogui.click())
            rect_logical = self.rect_store.get_logical()
            rect_physical = self.rect_store.get_physical()
        except Exception as exc:
            QMessageBox.critical(self, "Range", str(exc))
            return

        self._persist_settings()
        scale = self.rect_store.get_scale()

        # Create run directory with timestamp (including milliseconds to avoid collisions)
        run_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:17]  # YYYYMMDD_HHMMSS_mmm
        self.current_run_dir = self.project_dir / run_timestamp
        self.current_run_dir.mkdir(exist_ok=True)

        # DEBUG: Log both coordinate systems
        log_event(self.project_dir, "debug", "Capture coords",
                  f"logical={rect_logical}, physical={rect_physical}, scale={scale.logical_to_physical}")
        log_event(self.project_dir, "info", "Start capture", f"run={run_timestamp}, count={count}, wait={wait}, scale={scale.logical_to_physical}")
        self.capture_start_ts = time.monotonic()
        self.last_toast_pct = -1

        def page_action():
            if self.radio_click.isChecked():
                if self.focus_restore_check.isChecked():
                    # Use logical coordinates for clicking (same as capture rect)
                    click_point((rect_logical[0] + rect_logical[2] // 2, rect_logical[1] + rect_logical[3] // 2))
                    # Wait for focus to be restored (avoid double-click effect)
                    time.sleep(0.5)
                # Default: right-center (50px from right edge, vertical center) - logical coordinates
                default_x = rect_logical[0] + rect_logical[2] - 50
                default_y = rect_logical[1] + rect_logical[3] // 2

                # Use custom coordinates if provided (logical coordinates from UI)
                click_x_text = self.click_x_edit.text().strip()
                click_y_text = self.click_y_edit.text().strip()
                if click_x_text and click_y_text:
                    # Use logical coordinates directly (no conversion needed)
                    x = int(click_x_text)
                    y = int(click_y_text)
                else:
                    # Use default coordinates
                    x = default_x
                    y = default_y

                log_event(self.project_dir, "debug", "Page click", f"logical=({x}, {y}), from_ui=({click_x_text}, {click_y_text})")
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

        # Import capture_rect directly for subprocess mode (must be picklable)
        from capture.proc_capture import capture_rect

        # Initial focus click to activate the target window
        def initial_focus_click():
            # Click center of capture rect to gain focus
            click_point((rect_logical[0] + rect_logical[2] // 2, rect_logical[1] + rect_logical[3] // 2))

        start_worker(
            self.current_run_dir,  # Save to run-specific directory
            "page_%04d.png",
            rect_logical,  # Use logical coordinates for mss.grab() (confirmed working on macOS Qt)
            count,
            wait,
            page_action,
            capture_func_thread,
            capture_rect,  # Use module-level function directly
            self.queue,
            self.stop_flag,
            use_subprocess=self.subprocess_check.isChecked(),
            capture_timeout=max(0.5, float(self.timeout_edit.text() or "1.5")),
            retry_count=max(0, int(self.retry_edit.text() or "0")),
            initial_focus_click=initial_focus_click,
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
        from gui.export_dialog import ask_export_options

        # Find all run directories (YYYYMMDD_HHMMSS format)
        run_dirs = [d for d in self.project_dir.iterdir() if d.is_dir() and not d.name.startswith("_")]

        if not run_dirs:
            QMessageBox.warning(self, "PDF", "キャプチャフォルダが見つかりません")
            toast(self, "キャプチャフォルダがありません", level="warning")
            return

        # Sort by name (timestamp) and use the latest
        run_dirs.sort()
        selected_run_dir = run_dirs[-1]

        # If multiple runs exist, let user choose
        if len(run_dirs) > 1:
            from PySide6.QtWidgets import QInputDialog
            items = [d.name for d in reversed(run_dirs)]  # Latest first
            item, ok = QInputDialog.getItem(
                self, "キャプチャフォルダを選択",
                "PDFに変換するフォルダを選んでください:",
                items, 0, False
            )
            if ok and item:
                selected_run_dir = self.project_dir / item
            else:
                return

        # Find images in selected run directory
        images = sorted(selected_run_dir.glob("page_*.png"))

        if not images:
            QMessageBox.warning(self, "PDF", f"PNGが見つかりません: {selected_run_dir.name}")
            toast(self, "PNGがありません", level="warning")
            return

        # Ask for export options (path + quality)
        pdf_path, quality = ask_export_options(self, self.project_dir)

        if not pdf_path:
            return

        try:
            from storage.pdf_export import export_pdf
            export_pdf(images, pdf_path, jpeg_quality=quality)
            QMessageBox.information(self, "PDF", f"保存しました: {pdf_path}")
            log_event(self.project_dir, "info", "PDF exported", f"{selected_run_dir.name} -> {pdf_path}")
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
        """Show log viewer."""
        from utils.status import show_log_viewer
        show_log_viewer(self, self.project_dir)

    def _ensure_ready(self) -> bool:
        """Check if range is set (guards implementation placeholder)."""
        if self.rect_store.logical is None:
            QMessageBox.warning(self, "Range", "キャプチャ範囲を先に指定してください")
            return False
        return True

    def _show_help(self, title: str, message: str) -> None:
        """Show help message in a dialog."""
        QMessageBox.information(self, title, message)
