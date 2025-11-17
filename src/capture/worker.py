"""Capture worker skeleton using a thread and queue for UI updates."""

from __future__ import annotations

import multiprocessing
import threading
import time
from queue import Queue
from pathlib import Path
from typing import Callable, Tuple, Optional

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
    capture_func_thread: Callable[[Rect, Path, StopFlag], None],
    on_progress: Queue,
    stop_flag: StopFlag,
    capture_func_proc: Optional[Callable[[Rect, Path], None]] = None,
    log=log_event,
    use_subprocess: bool = False,
    capture_timeout: float = 2.0,
) -> None:
    """Capture loop.

    capture_func_thread receives stop_flag and should check it to remain responsive.
    When use_subprocess is True and capture_func_proc is provided, each capture is
    executed in a subprocess with a timeout to avoid hangs.
    """

    log(project_dir, "info", "Capture run started", f"count={count}, wait={wait_seconds}")
    for idx in range(1, count + 1):
        if stop_flag.is_set():
            log(project_dir, "info", "Stopped by user", f"seq={idx}")
            break

        dest = next_filename(project_dir, output_pattern, idx)
        log(project_dir, "debug", "Capturing frame", f"seq={idx}, dest={dest.name}")
        try:
            if use_subprocess and capture_func_proc is not None:
                proc = multiprocessing.Process(target=capture_func_proc, args=(rect, dest))
                proc.start()
                proc.join(capture_timeout)
                if proc.is_alive():
                    log(project_dir, "error", "Capture process timeout", f"seq={idx}")
                    proc.terminate()
                    proc.join()
                    on_progress.put(("error", idx, "Capture timeout"))
                    stop_flag.stop()
                    break
            else:
                cap_thread = threading.Thread(target=capture_func_thread, args=(rect, dest, stop_flag), daemon=True)
                cap_thread.start()
                # cooperative wait with stop responsiveness
                start_wait = time.monotonic()
                while cap_thread.is_alive():
                    elapsed = time.monotonic() - start_wait
                    remaining = max(0.0, capture_timeout - elapsed)
                    tick = min(0.05, remaining) if remaining > 0 else 0.0
                    if stop_flag.wait(tick):
                        log(project_dir, "info", "Stopped during capture", f"seq={idx}")
                        break
                    if remaining <= 0:
                        break
                # ensure worker finishes (bounded join)
                cap_thread.join(timeout=0.05)
                if cap_thread.is_alive():
                    log(project_dir, "error", "Capture thread hung", f"seq={idx}")
                    on_progress.put(("error", idx, "Capture thread hung"))
                    stop_flag.stop()
                    break
                if stop_flag.is_set():
                    break
                on_progress.put(("progress", idx))
        except Exception as exc:  # noqa: BLE001
            log(project_dir, "error", "Capture failed", str(exc))
            on_progress.put(("error", idx, str(exc)))
            break

        if stop_flag.is_set():
            log(project_dir, "info", "Stopped after capture", f"seq={idx}")
            break

        # page advance
        try:
            page_advance()
            log(project_dir, "debug", "Page advanced", f"seq={idx}")
        except Exception as exc:  # noqa: BLE001
            log(project_dir, "error", "Page advance failed", str(exc))
            on_progress.put(("error", idx, str(exc)))
            break

        # wait with fine-grained stop
        remaining = max(0.0, wait_seconds)
        slice_len = min(0.05, remaining) if remaining > 0 else 0.0
        while remaining > 0:
            if stop_flag.wait(slice_len):
                log(project_dir, "info", "Stopped during wait", f"seq={idx}")
                remaining = 0
                break
            remaining -= slice_len

    on_progress.put(("done",))
    log(project_dir, "info", "Capture run ended", f"completed={idx if 'idx' in locals() else 0}")


def start_worker(*args, **kwargs) -> threading.Thread:
    thread = threading.Thread(target=run_capture, args=args, kwargs=kwargs, daemon=True)
    thread.start()
    return thread
