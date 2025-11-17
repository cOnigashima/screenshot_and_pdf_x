"""Capture worker skeleton using a thread and queue for UI updates."""

from __future__ import annotations

import threading
import time
from queue import Queue
from pathlib import Path
from typing import Callable, Tuple

from capture.naming import next_filename
from capture.state import StopFlag
from utils.logging import log_event


Rect = Tuple[int, int, int, int]


def run_capture(
    project_dir: Path,
    output_pattern: str,
    rect: Rect,
    count: int,
    wait_seconds: float,
    page_advance: Callable[[], None],
    capture_func: Callable[[Rect, Path], None],
    on_progress: Queue,
    stop_flag: StopFlag,
) -> None:
    """Basic capture loop. capture_func should perform screenshot to dest path."""

    for idx in range(1, count + 1):
        if stop_flag.is_set():
            log_event(project_dir, "info", "Stopped by user", f"seq={idx}")
            break

        dest = next_filename(project_dir, output_pattern, idx)
        try:
            capture_func(rect, dest)
            on_progress.put(("progress", idx))
        except Exception as exc:  # noqa: BLE001
            log_event(project_dir, "error", "Capture failed", str(exc))
            on_progress.put(("error", idx, str(exc)))
            break

        if stop_flag.is_set():
            log_event(project_dir, "info", "Stopped after capture", f"seq={idx}")
            break

        # page advance
        try:
            page_advance()
        except Exception as exc:  # noqa: BLE001
            log_event(project_dir, "error", "Page advance failed", str(exc))
            on_progress.put(("error", idx, str(exc)))
            break

        # wait with stop responsiveness
        if stop_flag.wait(max(0.0, wait_seconds)):
            log_event(project_dir, "info", "Stopped during wait", f"seq={idx}")
            break

    on_progress.put(("done",))


def start_worker(*args, **kwargs) -> threading.Thread:
    thread = threading.Thread(target=run_capture, args=args, kwargs=kwargs, daemon=True)
    thread.start()
    return thread
