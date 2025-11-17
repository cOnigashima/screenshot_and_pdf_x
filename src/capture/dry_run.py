"""Dry-run capture: take a single frame to validate coords and permissions."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from utils.logging import log_event
from utils.permissions import all_required_permissions

Rect = Tuple[int, int, int, int]


def _is_black(img) -> bool:
    extrema = img.convert("RGB").getextrema()
    return all(lo == 0 and hi == 0 for lo, hi in extrema)


def run_dry_run(
    project_dir: Path,
    rect: Rect,
    output_name: str = "page_0001.png",
    log=log_event,
) -> Tuple[bool, Path, bool]:
    perm = all_required_permissions()
    out_path = project_dir / output_name
    if not perm.granted:
        log(project_dir, "error", "Permission check failed", perm.message)
        return False, out_path, False

    try:
        import mss
        from PIL import Image

        with mss.mss() as sct:
            monitor = {"top": rect[1], "left": rect[0], "width": rect[2], "height": rect[3]}
            shot = sct.grab(monitor)
            img = Image.frombytes("RGB", shot.size, shot.rgb)
            img.save(out_path)
        black = _is_black(img)
        log(project_dir, "info", "Dry-run success", f"rect={rect}, black={black}")
        return True, out_path, black
    except Exception as exc:  # noqa: BLE001
        log(project_dir, "error", "Dry-run failed", str(exc))
        return False, out_path, False
