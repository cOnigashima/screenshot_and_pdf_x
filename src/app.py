"""Tkinter entrypoint stub for GUI auto page capture app.

Currently wires top-level window and placeholder frames; real controls are
implemented incrementally in gui/control_panel.py etc.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

from gui.control_panel import ControlPanel
from gui.range_selector import select_range
from capture.rect_store import RectStore
from utils.scale import detect_scale
from utils.error_hook import install_global_error_hook


def create_root() -> tk.Tk:
    root = tk.Tk()
    root.title("Screenshot & PDF X")
    root.geometry("500x620")
    # light background to avoid dark-on-dark in some macOS themes
    root.configure(bg="#f2f2f2")
    # prefer a standard ttk theme for visibility
    try:
        style = ttk.Style(root)
        if style.theme_use() not in ("clam", "default", "alt"):
            style.theme_use("clam")
    except Exception:
        pass
    # bring to front to avoid hidden window issues on macOS
    root.lift()
    root.attributes('-topmost', True)
    root.after(150, root.attributes, '-topmost', False)
    return root


def main() -> None:
    root = create_root()

    header = ttk.Label(root, text="GUI Auto Page Capture", font=("Helvetica", 14))
    header.pack(pady=10)

    rect_store = RectStore()
    project_dir = Path.cwd() / "_tmp_project"
    project_dir.mkdir(exist_ok=True)

    install_global_error_hook(project_dir)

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
            messagebox.showinfo("範囲", f"保存しました: {logical}")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("範囲", str(exc))

    ttk.Button(root, text="キャプチャ範囲を指定", command=on_range).pack(pady=5)

    panel = ControlPanel(root, project_dir, rect_store)
    panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()
