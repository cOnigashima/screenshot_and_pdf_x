"""Dry-run capture: take a single frame to validate coords and permissions."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from utils.logging import log_event
from utils.permissions import all_required_permissions

Rect = Tuple[int, int, int, int]


def run_dry_run(project_dir: Path, rect: Rect, output_name: str = "page_0001.png") -> bool:
    perm = all_required_permissions()
    if not perm.granted:
        log_event(project_dir, "error", "Permission check failed", perm.message)
        return False

    try:
        import mss
        from PIL import Image

        with mss.mss() as sct:
            monitor = {"top": rect[1], "left": rect[0], "width": rect[2], "height": rect[3]}
            shot = sct.grab(monitor)
            img = Image.frombytes("RGB", shot.size, shot.rgb)
            out_path = project_dir / output_name
            img.save(out_path)
            # delete after preview to keep dry-run side-effect free
            out_path.unlink(missing_ok=True)
        log_event(project_dir, "info", "Dry-run success", f"rect={rect}")
        return True
    except Exception as exc:  # noqa: BLE001
        log_event(project_dir, "error", "Dry-run failed", str(exc))
        return False

