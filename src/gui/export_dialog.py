"""Simple export dialog with JPEG quality option."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, ttk
from pathlib import Path
from typing import Optional, Tuple


def ask_export_options(master: tk.Misc, initialdir: Optional[Path] = None) -> Tuple[Optional[Path], Optional[int]]:
    """Show save dialog + quality selector.

    Returns (pdf_path, jpeg_quality or None). jpeg_quality is set when
    "size reduction" is checked; otherwise None.
    """

    path = filedialog.asksaveasfilename(
        parent=master,
        defaultextension=".pdf",
        filetypes=[("PDF", "*.pdf")],
        initialdir=str(initialdir) if initialdir else None,
    )
    if not path:
        return None, None

    top = tk.Toplevel(master)
    top.title("PDFオプション")
    use_jpeg = tk.BooleanVar(value=True)
    quality = tk.IntVar(value=90)

    ttk.Checkbutton(top, text="省サイズモード(JPEG変換)", variable=use_jpeg).grid(row=0, column=0, sticky="w", padx=8, pady=6)
    ttk.Label(top, text="JPEG品質 (50-100)").grid(row=1, column=0, sticky="w", padx=8)
    slider = ttk.Scale(top, from_=50, to=100, orient="horizontal", variable=quality)
    slider.grid(row=2, column=0, sticky="we", padx=8)
    ttk.Label(top, textvariable=quality).grid(row=2, column=1, padx=4)

    chosen = {"ok": False}

    def ok():
        chosen["ok"] = True
        top.destroy()

    ttk.Button(top, text="OK", command=ok).grid(row=3, column=0, padx=8, pady=8, sticky="e")
    top.grab_set()
    master.wait_window(top)

    if not chosen["ok"]:
        return None, None
    return Path(path), (quality.get() if use_jpeg.get() else None)
