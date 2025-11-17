"""Project cleanup utilities."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Iterable


def cleanup_temp_dir(temp_dir: Path, keep: Iterable[Path] = ()) -> None:
    keep_set = {p.resolve() for p in keep}
    if not temp_dir.exists():
        return
    for child in temp_dir.iterdir():
        if child.resolve() in keep_set:
            continue
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink(missing_ok=True)
    # if only kept files are outside temp_dir, remove temp_dir
    try:
        if not list(temp_dir.iterdir()):
            temp_dir.rmdir()
    except Exception:
        pass

