"""Tkinter entrypoint stub for GUI auto page capture app.

Currently wires top-level window and placeholder frames; real controls are
implemented incrementally in gui/control_panel.py etc.
"""

import tkinter as tk
from tkinter import ttk


def create_root() -> tk.Tk:
    root = tk.Tk()
    root.title("Screenshot & PDF X")
    root.geometry("900x600")
    return root


def main() -> None:
    root = create_root()

    header = ttk.Label(root, text="GUI Auto Page Capture (prototype)", font=("Helvetica", 16))
    header.pack(pady=10)

    status = ttk.Label(root, text="Status: idle")
    status.pack(pady=5)

    ttk.Label(root, text="Controls will be added in gui/control_panel.py").pack(pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()
