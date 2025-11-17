"""Control panel UI for starting/stopping capture (prototype)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import time
from pathlib import Path
from queue import Queue
from typing import Callable

from automation.page_turn import send_key, click_point
from capture.worker import start_worker
from capture.state import StopFlag
from capture.dry_run import run_dry_run
from capture.proc_capture import capture_image
from capture.guard_logic import CaptureGuards

try:
    from PIL import Image, ImageTk
except Exception:  # noqa: BLE001
    Image = None
    ImageTk = None
from capture.rect_store import RectStore
from gui.guards import ensure_ready
from gui.help import show_help
from gui.export_dialog import ask_export_options
from utils.logging import log_event
from utils.scale import detect_scale
from utils.status import toast, build_status
from utils.disk_check import has_enough_space
from storage.settings import load_settings, save_settings, Settings
from storage.cleanup import cleanup_temp_dir
import pyautogui  # type: ignore


PAGE_KEY_OPTIONS = ["right", "pagedown"]


class ControlPanel(ttk.Frame):
    def __init__(self, master: tk.Misc, project_dir: Path, rect_store: RectStore) -> None:
        super().__init__(master)
        self.project_dir = project_dir
        self.rect_store = rect_store
        self.stop_flag = StopFlag()
        self.queue: Queue = Queue()
        self.capture_start_ts: float | None = None
        self.last_toast_pct: int = -1
        self.guards = CaptureGuards()
        self.keep_files: list[Path] = []
        self.keep_files: list[Path] = []
        self.capture_start_ts: float | None = None

        self.settings = load_settings(project_dir)
        self.count_var = tk.IntVar(value=self.settings.capture_count)
        self.wait_var = tk.DoubleVar(value=self.settings.wait_seconds)
        self.page_mode = tk.StringVar(value=self.settings.page_mode)
        self.page_key = tk.StringVar(value=self.settings.page_key)
        self.focus_restore = tk.BooleanVar(value=self.settings.focus_restore)
        self.click_x = tk.IntVar(value=self.settings.click_x)
        self.click_y = tk.IntVar(value=self.settings.click_y)
        self.retry_count = tk.IntVar(value=self.settings.retry_count)
        self.log_filter = tk.StringVar()
        self.log_level_filter = tk.StringVar(value="ALL")
        self.log_use_regex = tk.BooleanVar(value=False)
        self.log_auto_follow = tk.BooleanVar(value=True)
        self._update_click_hint()
        self.use_subprocess = tk.BooleanVar(value=self.settings.use_subprocess)
        self.capture_timeout = tk.DoubleVar(value=self.settings.capture_timeout)

        self.build_ui()

    def build_ui(self) -> None:
        ttk.Label(self, text="キャプチャ枚数").grid(row=0, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.count_var, width=7).grid(row=0, column=1)

        ttk.Label(self, text="待機秒").grid(row=1, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.wait_var, width=7).grid(row=1, column=1)
        ttk.Label(self, text="リトライ回数").grid(row=1, column=2, sticky="w")
        ttk.Entry(self, textvariable=self.retry_count, width=5).grid(row=1, column=3)
        ttk.Label(self, text="(0-3 推奨)").grid(row=1, column=4, sticky="w")

        ttk.Label(self, text="ページ送り").grid(row=2, column=0, sticky="w")
        ttk.Radiobutton(self, text="キー", variable=self.page_mode, value="key").grid(row=2, column=1, sticky="w")
        ttk.OptionMenu(self, self.page_key, self.page_key.get(), *PAGE_KEY_OPTIONS).grid(row=2, column=2)
        ttk.Radiobutton(self, text="クリック右中央", variable=self.page_mode, value="click").grid(row=3, column=1, sticky="w")

        ttk.Checkbutton(self, text="フォーカスを戻す(安全クリック)", variable=self.focus_restore).grid(row=4, column=0, columnspan=3, sticky="w")

        ttk.Label(self, text="クリック座標指定(論理)").grid(row=5, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.click_x, width=7).grid(row=5, column=1)
        ttk.Entry(self, textvariable=self.click_y, width=7).grid(row=5, column=2)
        ttk.Label(self, text="※未入力なら右端中央をクリック").grid(row=6, column=0, columnspan=3, sticky="w")
        self.click_hint = ttk.Label(self, text="現在: 右端中央 / フォーカス復帰 OFF", foreground="gray")
        self.click_hint.grid(row=7, column=0, columnspan=3, sticky="w")

        ttk.Checkbutton(self, text="サブプロセスキャプチャ(ハング防止)", variable=self.use_subprocess).grid(row=8, column=0, columnspan=3, sticky="w")
        ttk.Label(self, text="キャプチャtimeout(秒, 最小0.5)").grid(row=9, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.capture_timeout, width=7).grid(row=9, column=1)
        ttk.Label(self, text="Timeout超過=停止 (推奨1〜2s、長すぎるとハング)").grid(row=9, column=0, columnspan=3, sticky="w")
        ttk.Label(self, text="リトライ回数(合計試行=1+リトライ) 推奨0〜2").grid(row=10, column=0, columnspan=3, sticky="w")
        
        self.status = ttk.Label(self, text="Status: idle")
        self.status.grid(row=11, column=0, columnspan=3, sticky="w", pady=6)

        btn_run = ttk.Button(self, text="ドライラン", command=self.on_dry_run)
        btn_run.grid(row=12, column=0, pady=4)
        btn_start = ttk.Button(self, text="自動キャプチャ開始", command=self.on_start)
        btn_start.grid(row=12, column=1, pady=4)
        btn_stop = ttk.Button(self, text="緊急停止", command=self.on_stop)
        btn_stop.grid(row=12, column=2, pady=4)

        self.export_btn = ttk.Button(self, text="PDFとして保存", command=self.on_export)
        self.export_btn.grid(row=13, column=0, columnspan=3, pady=6)

        log_btn = ttk.Button(self, text="ログを表示", command=self.on_show_log)
        log_btn.grid(row=14, column=0, columnspan=3, pady=6)
        ttk.Checkbutton(self, text="ログ自動追従", variable=self.log_auto_follow).grid(row=15, column=0, columnspan=3, sticky="w")
        ttk.Button(self, text="ヘルプ", command=lambda: show_help(self)).grid(row=16, column=0, columnspan=3, pady=4)
        ttk.Button(self, text="一時ファイルクリーンアップ", command=self.on_cleanup).grid(row=17, column=0, columnspan=3, pady=4)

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
        self._update_click_hint()

    # stub: these handlers will be refined later
    def on_dry_run(self) -> None:
        if not ensure_ready(self.rect_store.logical is not None):
            return
        try:
            rect = self.rect_store.get_physical()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Range", str(exc)); return
        self._persist_settings()
        ok, path, is_black = run_dry_run(self.project_dir, rect)
        if not ok:
            self.status.configure(text="Dry-run failed")
            return
        msg = "Dry-run OK" + (" (black?)" if is_black else "")
        self.status.configure(text=msg)

        if Image and ImageTk:
            try:
                win = tk.Toplevel(self)
                win.title("Dry-run Preview")
                img = Image.open(path)
                preview = ImageTk.PhotoImage(img)
                label = ttk.Label(win, image=preview)
                label.image = preview  # keep ref
                label.pack()
                ttk.Button(win, text="Close", command=win.destroy).pack(pady=4)
                win.wait_window()
            except Exception as exc:  # noqa: BLE001
                messagebox.showwarning("Preview", f"プレビューに失敗: {exc}")
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass

    def on_start(self) -> None:
        # reset stop flag for each run
        self.stop_flag = StopFlag()

        if not ensure_ready(self.rect_store.logical is not None):
            return
        count = self.count_var.get()
        wait = self.wait_var.get()
        if count <= 0:
            messagebox.showerror("Count", "枚数は1以上にしてください"); return
        try:
            rect = self.rect_store.get_physical()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Range", str(exc)); return

        # disk check: use existing first frame size if present, else estimate from rect
        existing = sorted(self.project_dir.glob("page_*.png"))
        if existing:
            est_bytes = existing[0].stat().st_size
        else:
            est_bytes = estimate_png_bytes_from_rect(rect[2], rect[3], overhead=1.2)
        if est_bytes > 0 and not has_enough_space(self.project_dir, est_bytes, count):
            msg = f"空き容量が不足する可能性があります。\n推定必要 ~{int(est_bytes*count/1024/1024)} MB"
            if not messagebox.askyesno("ディスク残量", msg + "\n続行しますか？"):
                return

        self._persist_settings()

        scale = self.rect_store.get_scale()
        # reset guards per run to avoid cross-run duplicate leakage
        self.guards.reset()
        # warn if monitor scale/size changed since selection
        stored_phys = self.rect_store.get_screen_physical_size()
        try:
            current_phys = (pyautogui.size().width, pyautogui.size().height)
        except Exception:
            current_phys = None
        if stored_phys and current_phys and stored_phys != current_phys:
            messagebox.showwarning(
                "モニタ変更",
                "範囲選択時と現在の画面解像度が異なります。範囲を再指定してください。",
            )
            self.rect_store.logical = None
            return
        log_event(self.project_dir, "info", "Start capture", f"count={count}, wait={wait}, scale={scale.logical_to_physical}")
        self.capture_start_ts = time.monotonic()
        self.last_toast_pct = -1

        def page_action():
            if self.page_mode.get() == "click":
                if self.focus_restore.get():
                    click_point((rect[0] + rect[2] // 2, rect[1] + rect[3] // 2))
                if self.click_x.get() or self.click_y.get():
                    x = int(self.click_x.get() * scale.logical_to_physical)
                    y = int(self.click_y.get() * scale.logical_to_physical)
                else:
                    x = rect[0] + rect[2] - int(rect[2] * 0.1)
                    y = rect[1] + rect[3] // 2
                click_point((x, y))
            else:
                send_key(self.page_key.get())

        try:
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
                    should_stop, reason = self.guards.check(dest, is_black=False)
                    if should_stop:
                        raise RuntimeError(reason)

            def capture_func_proc(r, dest):
                capture_image(r, dest)

            def retry_decision(_attempt: int) -> bool:
                res = messagebox.askyesnocancel("重複/黒フレーム検出", "同じページを再撮影しますか？\nYes=リトライ / No=停止 / Cancel=停止")
                if res is None:
                    return False
                return res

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
                guards=self.guards,
                on_retry_decision=retry_decision,
            )
            self.export_btn.state(["disabled"])
            self.status.configure(text=build_status("Capturing…", 0, count, self.capture_start_ts))
            self.poll_queue()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Start", str(exc))

    def on_stop(self) -> None:
        self.stop_flag.stop()
        self.status.configure(text="Stopped")
        self.export_btn.state(["!disabled"])
        toast(self, "停止しました", level="warning")

    def on_export(self) -> None:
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

    def on_show_log(self) -> None:
        log_file = self.project_dir / "logs" / "app.log"
        if not log_file.exists():
            messagebox.showinfo("ログ", "ログがまだありません")
            return
        win = tk.Toplevel(self)
        win.title("Log Viewer")
        control_row = ttk.Frame(win)
        control_row.pack(fill=tk.X, padx=4, pady=2)
        ttk.Label(control_row, text="検索(部分/正規表現)").pack(side=tk.LEFT)
        entry = ttk.Entry(control_row, textvariable=self.log_filter, width=24)
        entry.pack(side=tk.LEFT, padx=4)
        ttk.Checkbutton(control_row, text="Regex", variable=self.log_use_regex).pack(side=tk.LEFT)
        ttk.Label(control_row, text="Level").pack(side=tk.LEFT, padx=2)
        level_menu = ttk.OptionMenu(control_row, self.log_level_filter, self.log_level_filter.get(), "ALL", "INFO", "WARNING", "ERROR")
        level_menu.pack(side=tk.LEFT, padx=2)
        ttk.Button(control_row, text="適用", command=lambda: load_log()).pack(side=tk.LEFT, padx=2)
        auto_chk = ttk.Checkbutton(control_row, text="自動追従", variable=self.log_auto_follow)
        auto_chk.pack(side=tk.LEFT, padx=4)

        txt = tk.Text(win, width=100, height=30)
        txt.pack(fill=tk.BOTH, expand=True)

        def load_log() -> None:
            try:
                content = log_file.read_text()[-12000:]
            except Exception as exc:  # noqa: BLE001
                content = f"Failed to read log: {exc}"
            filt = self.log_filter.get()
            levels = None if self.log_level_filter.get() == "ALL" else [self.log_level_filter.get()]
            content, tags = filter_and_color_log(content, filt, levels=levels, use_regex=self.log_use_regex.get())
            txt.configure(state="normal")
            txt.delete("1.0", tk.END)
            txt.insert("1.0", content)
            txt.tag_config("ERROR", foreground="red")
            txt.tag_config("WARNING", foreground="orange")
            txt.tag_config("INFO", foreground="black")
            txt.tag_config("FILT", background="#fff6b3")
            for line_no, tag in tags:
                txt.tag_add(tag, f"{line_no}.0", f"{line_no}.end")
            txt.configure(state="disabled")

        btn_frame = ttk.Frame(win)
        btn_frame.pack(fill=tk.X, pady=4)
        ttk.Button(btn_frame, text="更新", command=load_log).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Copy", command=lambda: self._copy_to_clipboard(txt)).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="閉じる", command=win.destroy).pack(side=tk.RIGHT, padx=4)

        load_log()

        def auto_follow() -> None:
            if not self.log_auto_follow.get():
                return
            load_log()
            win.after(1500, auto_follow)

        auto_follow()

    def _copy_to_clipboard(self, widget: tk.Text) -> None:
        try:
            text = widget.get("1.0", tk.END)
            self.clipboard_clear()
            self.clipboard_append(text)
        except Exception:
            pass

    def _cleanup_temp(self, keep: list[Path]) -> None:
        try:
            cleanup_temp_dir(self.project_dir, keep=keep)
        except Exception:
            pass

    def on_cleanup(self) -> None:
        keep = list(self.project_dir.glob("**/*.pdf")) + list(self.project_dir.glob("logs/*"))
        if not messagebox.askyesno("クリーンアップ", "PNGを含む一時ファイルを削除しますか？\nPDFとログは残します。"):
            return
        self._cleanup_temp(keep=keep)
        toast(self, "一時ファイルを削除しました", level="info")

    def poll_queue(self) -> None:
        while not self.queue.empty():
            item = self.queue.get()
            kind = item[0]
            if kind == "progress":
                _, idx = item
                total = self.count_var.get()
                self.status.configure(text=build_status("Capturing…", idx, total, self.capture_start_ts))
                pct = int(idx * 100 / max(1, total))
                if pct >= self.last_toast_pct + 10:
                    toast(self, f"{idx}/{total} キャプチャ完了", level="info", duration_ms=1200)
                    self.last_toast_pct = pct
            elif kind == "error":
                _, idx, msg = item
                self.status.configure(text=f"Error at {idx}: {msg}")
                self.stop_flag.stop()
                self.export_btn.state(["!disabled"])
                toast(self, f"Error at {idx}: {msg}", level="error", duration_ms=2500)
            elif kind == "done":
                total = self.count_var.get()
                self.status.configure(text=f"Completed ({total} files)")
                self.stop_flag.stop()
                self.export_btn.state(["!disabled"])
                toast(self, f"完了 {total} 枚", level="info", duration_ms=1800)
        # keep polling while running
        if not self.stop_flag.is_set():
            self.after(100, self.poll_queue)

    def _update_click_hint(self) -> None:
        if not hasattr(self, "click_hint"):
            return
        if self.page_mode.get() != "click":
            text = "送信方法: キー送信"
        else:
            coords = (
                f"({self.click_x.get()}, {self.click_y.get()})"
                if self.click_x.get() or self.click_y.get()
                else "右端中央"
            )
            focus = "ON" if self.focus_restore.get() else "OFF"
            text = f"クリック座標: {coords} / フォーカス復帰 {focus}"
        self.click_hint.configure(text=text)
