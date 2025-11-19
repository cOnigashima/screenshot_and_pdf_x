"""Tkinter entrypoint stub for GUI auto page capture app.

Currently wires top-level window and placeholder frames; real controls are
implemented incrementally in gui/control_panel.py etc.
"""

import sys
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import traceback
import warnings


BG_COLOR = "#f0f0f0"
FG_COLOR = "#111111"
ACCENT_COLOR = "#4a90e2"

from gui.control_panel import ControlPanel
from gui.range_selector import select_range
from capture.rect_store import RectStore
from utils.scale import detect_scale
from utils.error_hook import install_global_error_hook
from utils.status import toast


def create_root() -> tk.Tk:
    root = tk.Tk()
    style = ttk.Style(root)
    # Stick to native themes that ship with old macOS Tk to avoid PNG/icon loads.
    for candidate in ("classic", "alt", "default"):
        try:
            style.theme_use(candidate)
            print(f"[ui] theme selected: {candidate}")
            break
        except Exception:
            continue

    root.title("Screenshot & PDF X")
    root.geometry("640x720")
    # Light, safe defaults
    bg = BG_COLOR
    fg = FG_COLOR
    accent = ACCENT_COLOR
    root.configure(bg=bg)
    # classic Tk defaults
    root.option_add("*Background", bg)
    root.option_add("*Foreground", fg)
    root.option_add("*Font", "Helvetica 12")
    root.option_add("*TCombobox*Listbox*Background", "white")

    # Themes list (if available)
    try:
        print(f"[ui] themes available: {style.theme_names()}")
        print(f"[ui] theme in use: {style.theme_use()}")
    except Exception:
        pass

    # Always apply palette so foreground/background are visible and consistent.
    style.configure(".", background=bg, foreground=fg)
    style.map(
        ".",
        background=[("active", bg), ("disabled", bg)],
        foreground=[("active", fg), ("disabled", fg)],
    )
    # Configure specific ttk widgets to ensure colors are applied (aqua theme may ignore direct params)
    for cls in ("TFrame", "TLabelframe", "TLabel", "TEntry", "TCombobox", "TButton"):
        style.configure(cls, background=bg, foreground=fg)
    # Custom label styles for colored text
    style.configure("Red.TLabel", background=bg, foreground="#ff6b6b")
    style.configure("Gray.TLabel", background=bg, foreground="#aaaaaa")
    style.configure("LightGray.TLabel", background=bg, foreground="#cbd3df")
    # keep only a subtle primary button; leave others to platform defaults
    style.configure("Primary.TButton", background=accent, foreground="white")
    style.map("Primary.TButton", background=[("active", "#3f7dc2")], foreground=[("active", "white")])
    # Apply palette for classic Tk widgets too.
    try:
        root.tk_setPalette(background=bg, foreground=fg, activeBackground=accent, highlightColor=accent)
    except Exception:
        pass
    # bring to front to avoid hidden window issues on macOS
    root.lift()
    root.attributes('-topmost', True)
    root.after(150, root.attributes, '-topmost', False)
    return root


def main() -> None:
    # Debug info: show which interpreter launched the GUI (matches venv check)
    print(f"sys.executable={sys.executable}")

    root = create_root()
    bg = BG_COLOR
    fg = FG_COLOR

    content = tk.Frame(root, bg=bg)
    # place to guarantee it covers the entire client area even if pack is weird on older Tk
    content.place(x=0, y=0, relwidth=1, relheight=1)
    print(f"[ui] root bg={root['background']}, content bg={content['background']}")

    header = tk.Label(content, text="GUI Auto Page Capture", font=("Helvetica", 16, "bold"), bg=BG_COLOR, fg=FG_COLOR)
    header.pack(pady=8)

    rect_store = RectStore()
    project_dir = Path.cwd() / "_tmp_project"
    project_dir.mkdir(exist_ok=True)

    install_global_error_hook(project_dir)

    range_var = tk.StringVar(value="現在の範囲: 未設定")

    def update_range_label(rect=None):
        if rect is None:
            range_var.set("現在の範囲: 未設定")
        else:
            x, y, w, h = rect
            range_var.set(f"現在の範囲: ({x}, {y}, {w}, {h})")

    def on_range():
        try:
            logical = select_range(root)
            logical_size = (root.winfo_screenwidth(), root.winfo_screenheight())
            scale = detect_scale(logical_size)
            try:
                import pyautogui  # type: ignore

                phys_size = (pyautogui.size().width, pyautogui.size().height)
            except Exception:
                phys_size = None
            rect_store.set_logical(logical, scale, phys_size)
            update_range_label(logical)
            toast(root, f"範囲を保存しました: {logical}")
        except Exception as exc:  # noqa: BLE001
            toast(root, f"範囲エラー: {exc}", level="error")

    range_frame = ttk.LabelFrame(content, text="Step 1: キャプチャ範囲を指定")
    range_frame.pack(fill=tk.X, padx=10, pady=8)

    primary_btn = ttk.Button(range_frame, text="① キャプチャ範囲を指定", command=on_range, style="Primary.TButton")
    primary_btn.pack(side=tk.LEFT, padx=6, pady=6)

    ttk.Label(range_frame, textvariable=range_var, style="Red.TLabel").pack(side=tk.LEFT, padx=8)
    ttk.Label(range_frame, text="(画面がグレーになったらドラッグ→赤枠。Escでキャンセル)", style="LightGray.TLabel").pack(anchor="w", padx=6, pady=2)
    update_range_label(rect_store.logical)

    ttk.Label(content, text="Step 2: 下のボタンでドライラン/開始", style="Gray.TLabel").pack(anchor="w", padx=12, pady=(0, 4))

    panel = ControlPanel(content, project_dir, rect_store)
    panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    root.mainloop()


if __name__ == "__main__":
    # Log stdout/stderr and warnings to file for easier troubleshooting
    log_path = Path.cwd() / "app_ui.log"

    class Tee:
        def __init__(self, *streams):
            self.streams = streams

        def write(self, data):
            for s in self.streams:
                try:
                    s.write(data)
                except Exception:
                    pass

        def flush(self):
            for s in self.streams:
                try:
                    s.flush()
                except Exception:
                    pass

    log_file = log_path.open("a", encoding="utf-8")
    # prepend a session divider
    log_file.write("\n==== app start ====" + "\n")
    log_file.flush()

    # tee stdout/stderr
    sys.stdout = Tee(sys.stdout, log_file)
    sys.stderr = Tee(sys.stderr, log_file)

    # route warnings to log file too
    def _log_warning(message, category, filename, lineno, file=None, line=None):
        text = warnings.formatwarning(message, category, filename, lineno, line)
        log_file.write(text)
        log_file.flush()
        # also show in stderr to keep visibility if running from console
        try:
            sys.__stderr__.write(text)
        except Exception:
            pass

    warnings.showwarning = _log_warning  # type: ignore

    try:
        main()
    except Exception:
        traceback.print_exc()
    finally:
        try:
            log_file.flush()
            log_file.close()
        except Exception:
            pass
