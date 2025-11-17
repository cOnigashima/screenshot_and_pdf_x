"""CLI fallback capture using OS tools (best-effort, macOS/Windows only)."""
from __future__ import annotations

import platform
import subprocess
from pathlib import Path
from typing import Tuple

Rect = Tuple[int, int, int, int]


def capture_via_cli(rect: Rect, dest: Path) -> None:
    sysname = platform.system()
    if sysname == "Darwin":
        # screencapture -R x,y,w,h dest
        x, y, w, h = rect
        cmd = ["screencapture", "-R", f"{x},{y},{w},{h}", str(dest)]
    elif sysname == "Windows":
        # nircmd or powershell; fallback to pyautogui pillow if not available
        raise RuntimeError("Windows CLI capture not implemented; install nircmd")
    else:
        raise RuntimeError("CLI capture not supported on this OS")

    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"CLI capture failed: {result.stderr.decode(errors='ignore')}")
    if not dest.exists():
        raise RuntimeError("CLI capture produced no file")
