"""Simple tk/ttk control panel with grouped settings and aligned rows."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from pathlib import Path
from queue import Queue
import time

from automation.page_turn import send_key, click_point
from capture.worker import start_worker
from capture.state import StopFlag
from capture.dry_run import run_dry_run
from capture.rect_store import RectStore
from gui.guards import ensure_ready
from utils.logging import log_event
from utils.scale import detect_scale
from storage.settings import load_settings, save_settings, Settings
from utils.status import toast, build_status, filter_and_color_log


PAGE_KEY_OPTIONS = ["right", "pagedown"]


class ControlPanel(tk.Frame):
    def __init__(self, master: tk.Misc, project_dir: Path, rect_store: RectStore) -> None:
        super().__init__(master, bg=master.cget("bg"))
        self.configure(padx=12, pady=12)
        self.project_dir = project_dir
        self.rect_store = rect_store
        self.stop_flag = StopFlag()
        self.queue: Queue = Queue()
        self.capture_start_ts: float | None = None
        self.last_toast_pct: int = -1

        self.settings = load_settings(project_dir)
        self.count_var = tk.IntVar(value=self.settings.capture_count)
        self.wait_var = tk.DoubleVar(value=self.settings.wait_seconds)
        self.page_mode = tk.StringVar(value=self.settings.page_mode)
        self.page_key = tk.StringVar(value=self.settings.page_key)
        self.focus_restore = tk.BooleanVar(value=self.settings.focus_restore)
        self.click_x = tk.IntVar(value=self.settings.click_x)
        self.click_y = tk.IntVar(value=self.settings.click_y)
        self.use_subprocess = tk.BooleanVar(value=self.settings.use_subprocess)
        self.capture_timeout = tk.DoubleVar(value=self.settings.capture_timeout)
        self.retry_count = tk.IntVar(value=self.settings.retry_count)

        self.log_filter = tk.StringVar()
        self.log_level_filter = tk.StringVar(value="ALL")
        self.log_use_regex = tk.BooleanVar(value=False)
        self.log_auto_follow = tk.BooleanVar(value=True)

        self._build_ui()

    def _build_ui(self) -> None:
        # Top action buttons
        actions = ttk.Frame(self)
        actions.pack(fill=tk.X, pady=(0, 10))
        for i in range(4):
            actions.columnconfigure(i, weight=1, uniform="actions")
        ttk.Button(actions, text="開始", command=self.on_start).grid(row=0, column=0, padx=4, pady=4, sticky="we")
        ttk.Button(actions, text="ドライラン", command=self.on_dry_run).grid(row=0, column=1, padx=4, pady=4, sticky="we")
        ttk.Button(actions, text="緊急停止", command=self.on_stop).grid(row=0, column=2, padx=4, pady=4, sticky="we")
        ttk.Button(actions, text="PDFとして保存", command=self.on_export).grid(row=0, column=3, padx=4, pady=4, sticky="we")

        # Capture settings
        capture_frame = ttk.LabelFrame(self, text="キャプチャ設定")
        capture_frame.pack(fill=tk.X, pady=6)
        for i in range(4):
            capture_frame.columnconfigure(i, weight=1)
        ttk.Label(capture_frame, text="キャプチャ枚数").grid(row=0, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(capture_frame, textvariable=self.count_var, width=12).grid(row=0, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(capture_frame, text="待機秒").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(capture_frame, textvariable=self.wait_var, width=12).grid(row=1, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(capture_frame, text="リトライ回数 (推奨0-2)").grid(row=1, column=2, sticky="e", padx=6, pady=4)
        ttk.Entry(capture_frame, textvariable=self.retry_count, width=8).grid(row=1, column=3, sticky="w", padx=6, pady=4)
        ttk.Label(capture_frame, text="Timeout(秒)").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(capture_frame, textvariable=self.capture_timeout, width=12).grid(row=2, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(capture_frame, text="Timeout超過で停止。推奨1-2秒").grid(row=2, column=2, columnspan=2, sticky="w", padx=6, pady=4)

        # Page turning
        page_frame = ttk.LabelFrame(self, text="ページ送り")
        page_frame.pack(fill=tk.X, pady=6)
        page_frame.columnconfigure(1, weight=1)
        ttk.Radiobutton(page_frame, text="キー", variable=self.page_mode, value="key").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        ttk.OptionMenu(page_frame, self.page_key, self.page_key.get(), *PAGE_KEY_OPTIONS).grid(row=0, column=1, sticky="w", padx=6, pady=4)
        ttk.Radiobutton(page_frame, text="クリック右中央", variable=self.page_mode, value="click").grid(row=1, column=0, sticky="w", padx=6, pady=2)

        # Click / focus settings
        click_frame = ttk.LabelFrame(self, text="クリック設定")
        click_frame.pack(fill=tk.X, pady=6)
        for i in range(3):
            click_frame.columnconfigure(i, weight=1)
        ttk.Checkbutton(click_frame, text="フォーカスを戻す", variable=self.focus_restore).grid(row=0, column=0, columnspan=2, sticky="w", padx=6, pady=4)
        ttk.Label(click_frame, text="クリック座標(論理)").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(click_frame, textvariable=self.click_x, width=10).grid(row=1, column=1, sticky="w", padx=4, pady=4)
        ttk.Entry(click_frame, textvariable=self.click_y, width=10).grid(row=1, column=2, sticky="w", padx=4, pady=4)

        # Options
        options_frame = ttk.LabelFrame(self, text="オプション")
        options_frame.pack(fill=tk.X, pady=6)
        ttk.Checkbutton(options_frame, text="サブプロセスキャプチャ", variable=self.use_subprocess).grid(row=0, column=0, sticky="w", padx=6, pady=4)

        # Status + log
        status_frame = ttk.Frame(self)
        status_frame.pack(fill=tk.X, pady=8)
        self.status = ttk.Label(status_frame, text="Status: idle", anchor="w")
        self.status.pack(fill=tk.X, padx=4, pady=4)

        ttk.Button(self, text="ログを表示", command=self.on_show_log).pack(fill=tk.X, pady=(0, 4))

    def _persist_settings(self) -> None:
        self.settings = Settings(
            capture_count=self.count_var.get(),
            wait_seconds=self.wait_var.get(),
            page_mode=self.page_mode.get(),
            page_key=self.page_key.get(),
            click_x=self.click_x.get(),
            click_y=self.click_y.get(),
            focus_restore=self.focus_restore.get(),
            use_subprocess=self.use_subprocess.get(),
            capture_timeout=self.capture_timeout.get(),
            retry_count=max(0, self.retry_count.get()),
        )
        save_settings(self.project_dir, self.settings)

    # Handlers
    def on_dry_run(self) -> None:
        if not ensure_ready(self.rect_store.logical is not None):
            return
        try:
            rect = self.rect_store.get_physical()
        except Exception as exc:  # noqa: BLE001
            tk.messagebox.showerror("Range", str(exc)); return
        self._persist_settings()
        ok, path, is_black = run_dry_run(self.project_dir, rect)
        if not ok:
            self.status.config(text="Dry-run failed")
            toast(self, "Dry-run failed", level="error")
            return
        msg = "Dry-run OK" + (" (black?)" if is_black else "")
        self.status.config(text=msg)
        toast(self, msg, level="info")

    def on_start(self) -> None:
        self.stop_flag = StopFlag()
        if not ensure_ready(self.rect_store.logical is not None):
            return
        count = self.count_var.get()
        wait = self.wait_var.get()
        if count <= 0:
            tk.messagebox.showerror("Count", "枚数は1以上にしてください"); return
        try:
            rect = self.rect_store.get_physical()
        except Exception as exc:  # noqa: BLE001
            tk.messagebox.showerror("Range", str(exc)); return

        self._persist_settings()
        scale = self.rect_store.get_scale()
        log_event(self.project_dir, "info", "Start capture", f"count={count}, wait={wait}, scale={scale.logical_to_physical}")
        self.capture_start_ts = time.monotonic()
        self.last_toast_pct = -1

        def page_action():
            if self.page_mode.get() == "click":
                if self.focus_restore.get():
                    click_point((rect[0] + rect[2] // 2, rect[1] + rect[3] // 2))
                x = rect[0] + rect[2] - int(rect[2] * 0.1) if not self.click_x.get() else int(self.click_x.get() * scale.logical_to_physical)
                y = rect[1] + rect[3] // 2 if not self.click_y.get() else int(self.click_y.get() * scale.logical_to_physical)
                click_point((x, y))
            else:
                send_key(self.page_key.get())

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
            use_subprocess=self.use_subprocess.get(),
            capture_timeout=max(0.5, self.capture_timeout.get()),
            retry_count=max(0, self.retry_count.get()),
        )
        self.status.config(text=build_status("Capturing…", 0, count, self.capture_start_ts))
        self.poll_queue()

    def on_stop(self) -> None:
        self.stop_flag.stop()
        self.status.config(text="Stopped")
        toast(self, "停止しました", level="warning")

    def on_export(self) -> None:
        from tkinter import filedialog, messagebox
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        pdf_path = Path(path)
        images = sorted(self.project_dir.glob("page_*.png"))
        if not images:
            messagebox.showwarning("PDF", "PNGが見つかりません")
            toast(self, "PNGがありません", level="warning")
            return
        use_jpeg = messagebox.askyesno("PDF", "省サイズモード(JPEG変換)を使用しますか？")
        quality = 90 if use_jpeg else None
        try:
            from storage.pdf_export import export_pdf

            export_pdf(images, pdf_path, jpeg_quality=quality)
            messagebox.showinfo("PDF", f"保存しました: {pdf_path}")
            log_event(self.project_dir, "info", "PDF exported", str(pdf_path))
            toast(self, f"PDF出力完了: {pdf_path.name}", level="info")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("PDF", str(exc))
            toast(self, f"PDF出力失敗: {exc}", level="error")

    def poll_queue(self) -> None:
        while not self.queue.empty():
            item = self.queue.get()
            kind = item[0]
            if kind == "progress":
                _, idx = item
                total = self.count_var.get()
                self.status.config(text=build_status("Capturing…", idx, total, self.capture_start_ts))
            elif kind == "error":
                _, idx, msg = item
                self.status.config(text=f"Error at {idx}: {msg}")
                self.stop_flag.stop()
                toast(self, f"Error at {idx}: {msg}", level="error")
            elif kind == "done":
                total = self.count_var.get()
                self.status.config(text=f"Completed ({total} files)")
                self.stop_flag.stop()
                toast(self, "Capture completed", level="info")
        if not self.stop_flag.is_set():
            self.after(100, self.poll_queue)

    def on_show_log(self) -> None:
        from tkinter import messagebox
        log_file = self.project_dir / "logs" / "app.log"
        if not log_file.exists():
            messagebox.showinfo("ログ", "ログがまだありません")
            return
        win = tk.Toplevel(self)
        win.title("Log Viewer")
        win.configure(bg="#f7f7f7")
        control_row = tk.Frame(win, bg="#f7f7f7")
        control_row.pack(fill=tk.X, padx=4, pady=2)
        tk.Label(control_row, text="検索", bg="#f7f7f7").pack(side=tk.LEFT)
        tk.Entry(control_row, textvariable=self.log_filter, width=20).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(control_row, text="Regex", variable=self.log_use_regex, bg="#f7f7f7").pack(side=tk.LEFT)
        tk.Label(control_row, text="Level", bg="#f7f7f7").pack(side=tk.LEFT, padx=2)
        level_menu = tk.OptionMenu(control_row, self.log_level_filter, "ALL", "INFO", "WARNING", "ERROR")
        level_menu.pack(side=tk.LEFT, padx=2)
        tk.Button(control_row, text="適用", command=lambda: load_log()).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(control_row, text="自動追従", variable=self.log_auto_follow, bg="#f7f7f7").pack(side=tk.LEFT, padx=4)

        txt = tk.Text(win, width=100, height=30)
        txt.pack(fill=tk.BOTH, expand=True)

        def load_log() -> None:
            try:
                content = log_file.read_text()[-12000:]
            except Exception as exc:  # noqa: BLE001
                content = f"Failed to read log: {exc}"
            levels = None if self.log_level_filter.get() == "ALL" else [self.log_level_filter.get()]
            content_f, tags = filter_and_color_log(content, self.log_filter.get(), levels=levels, use_regex=self.log_use_regex.get())
            txt.configure(state="normal")
            txt.delete("1.0", tk.END)
            txt.insert("1.0", content_f)
            txt.tag_config("ERROR", foreground="red")
            txt.tag_config("WARNING", foreground="orange")
            txt.tag_config("INFO", foreground="black")
            txt.tag_config("FILT", background="#fff6b3")
            for line_no, tag in tags:
                txt.tag_add(tag, f"{line_no}.0", f"{line_no}.end")
            txt.configure(state="disabled")

        btn_frame = tk.Frame(win, bg="#f7f7f7")
        btn_frame.pack(fill=tk.X, pady=4)
        tk.Button(btn_frame, text="更新", command=load_log).pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="閉じる", command=win.destroy).pack(side=tk.RIGHT, padx=4)

        load_log()

        def auto_follow():
            if not self.log_auto_follow.get():
                return
            load_log()
            win.after(1500, auto_follow)

        auto_follow()
