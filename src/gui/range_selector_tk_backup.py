"""Simple Tkinter drag-to-select overlay to choose capture rectangle."""

from __future__ import annotations

import tkinter as tk
from typing import Tuple

from utils.scale import detect_scale

Rect = Tuple[int, int, int, int]


def select_range(root: tk.Tk) -> Rect:
    """Blocks with a fullscreen translucent overlay to select a rectangle.

    Returns (x, y, w, h) in logical screen coordinates.
    """

    overlay = tk.Toplevel(root)
    overlay.attributes("-fullscreen", True)
    overlay.attributes("-alpha", 0.35)
    overlay.configure(bg="#000000")
    overlay.lift()
    overlay.focus_set()

    canvas = tk.Canvas(overlay, cursor="cross", highlightthickness=0)
    canvas.pack(fill=tk.BOTH, expand=True)

    logical_size = (root.winfo_screenwidth(), root.winfo_screenheight())
    try:
        scale = detect_scale(logical_size)
        scale_text = f"scale ≈ {scale.logical_to_physical:.2f}x"
    except Exception:
        scale_text = "scale n/a"

    start = {"x": 0, "y": 0}
    rect_id = {"id": None}
    crosshair = {"h": None, "v": None}
    text_ids = {"hint": None, "scale": None}
    result = {"rect": None}

    # instruction hint top-left
    text_ids["hint"] = canvas.create_text(
        12, 12, anchor="nw", fill="black", font=("Helvetica", 14, "bold"),
        text="ドラッグで範囲指定、Escでキャンセル",
    )
    text_ids["scale"] = canvas.create_text(
        14, 36, anchor="nw", fill="black", font=("Helvetica", 11), text=scale_text,
    )

    def on_press(event):
        start["x"], start["y"] = event.x, event.y
        rect_id["id"] = canvas.create_rectangle(
            event.x,
            event.y,
            event.x,
            event.y,
            outline="#ff4444",
            width=3,
            fill="",
        )
        _update_crosshair(event.x, event.y)

    def on_move(event):
        if rect_id["id"] is None:
            return
        canvas.coords(rect_id["id"], start["x"], start["y"], event.x, event.y)
        _update_crosshair(event.x, event.y)

    def on_release(event):
        if rect_id["id"] is None:
            return
        x1, y1 = start["x"], start["y"]
        x2, y2 = event.x, event.y
        x_min, y_min = min(x1, x2), min(y1, y2)
        w, h = abs(x2 - x1), abs(y2 - y1)
        result["rect"] = (x_min, y_min, w, h)
        overlay.destroy()

    def _update_crosshair(x: int, y: int) -> None:
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if not crosshair["h"]:
            crosshair["h"] = canvas.create_line(0, y, width, y, fill="black", dash=(4, 2))
            crosshair["v"] = canvas.create_line(x, 0, x, height, fill="black", dash=(4, 2))
        else:
            canvas.coords(crosshair["h"], 0, y, width, y)
            canvas.coords(crosshair["v"], x, 0, x, height)

    def on_escape(event=None):  # noqa: ANN001
        result["rect"] = None
        overlay.destroy()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_move)
    canvas.bind("<ButtonRelease-1>", on_release)
    canvas.bind("<Escape>", on_escape)
    overlay.bind("<Escape>", on_escape)

    root.wait_window(overlay)

    rect = result["rect"]
    if rect is None:
        raise RuntimeError("Range selection cancelled")
    return rect
