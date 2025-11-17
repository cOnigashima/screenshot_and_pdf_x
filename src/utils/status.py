"""Status/notification helpers: toast UI and ETA formatting."""

from __future__ import annotations

import tkinter as tk
import time
from typing import Optional, List, Tuple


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


def filter_and_color_log(
    content: str,
    filt: str,
    levels: Optional[List[str]] = None,
    use_regex: bool = False,
) -> Tuple[str, List[Tuple[int, str]]]:
    """Filter lines and produce level/filt tags.

    - filt: substring or regex (case-insensitive) if use_regex=True
    - levels: list of levels to include (e.g., ["ERROR","WARNING"]). None=all.
    Returns: (filtered_content, [(line_no, tag)]) where tag in {ERROR, WARNING, INFO, FILT}.
    """
    import re

    filt_lower = (filt or "").lower().strip()
    filt_re = re.compile(filt, re.IGNORECASE) if use_regex and filt_lower else None
    want_levels = set(levels) if levels else {"ERROR", "WARNING", "INFO"}
    tags: List[Tuple[int, str]] = []
    out_lines: List[str] = []
    for line in content.splitlines():
        level_tag = None
        if "[ERROR]" in line:
            level_tag = "ERROR"
        elif "[WARNING]" in line:
            level_tag = "WARNING"
        elif "[INFO]" in line:
            level_tag = "INFO"
        if level_tag and level_tag not in want_levels:
            continue

        include = True
        if filt_lower:
            if filt_re:
                include = bool(filt_re.search(line))
            else:
                include = filt_lower in line.lower()
        if include:
            out_lines.append(line)
            line_no = len(out_lines)
            if level_tag:
                tags.append((line_no, level_tag))
            if filt_lower and ((filt_re and filt_re.search(line)) or (not filt_re and filt_lower in line.lower())):
                tags.append((line_no, "FILT"))
    return "\n".join(out_lines), tags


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
