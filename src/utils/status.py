"""Status/notification helpers: toast UI and ETA formatting."""

from __future__ import annotations

import tkinter as tk
import time
from typing import Optional


def toast(root: tk.Misc, message: str, duration_ms: int = 2000, level: str = "info", max_width: int = 320) -> None:
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    colors = {
        "info": "#eef",
        "warning": "#ffe7b3",
        "error": "#ffcccc",
    }
    bg = colors.get(level, "#eef")
    frame = tk.Frame(win, bg=bg, bd=1, relief="solid")
    frame.pack(fill=tk.BOTH, expand=True)
    label = tk.Label(frame, text=message, bg=bg, padx=10, pady=6, wraplength=max_width)
    label.pack()

    # position bottom-right of root
    root.update_idletasks()
    x = root.winfo_rootx() + root.winfo_width() - 300
    y = root.winfo_rooty() + root.winfo_height() - 80
    win.geometry(f"280x50+{x}+{y}")

    win.after(duration_ms, win.destroy)


def format_eta(elapsed: float, done: int, total: int) -> Optional[float]:
    """Return estimated remaining seconds (float) or None if not computable."""
    if done <= 0 or total <= 0 or done > total or elapsed < 0:
        return None
    rate = elapsed / done
    remaining = total - done
    return remaining * rate


def build_status(prefix: str, done: int, total: int, start_ts: Optional[float]) -> str:
    """Compose status string with optional ETA."""
    base = f"{prefix} ({done} / {total})"
    if start_ts is None:
        return base
    elapsed = max(0.0, time.monotonic() - start_ts)
    eta = format_eta(elapsed, done, total)
    if eta is None:
        return base
    eta_disp = max(0.1, round(eta, 1))
    return f"{base} ETA ~{eta_disp}s"
