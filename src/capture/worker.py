"""Capture worker skeleton using a thread/subprocess and queue for UI updates."""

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
from capture.guard_logic import CaptureGuards


Rect = Tuple[int, int, int, int]


def run_capture(
    project_dir: Path,
    output_pattern: str,
    rect: Rect,
    count: int,
    wait_seconds: float,
    page_advance: Callable[[], None],
    capture_func_thread: Callable[[Rect, Path, StopFlag], None],
    capture_func_proc: Optional[Callable[[Rect, Path], None]] = None,
    on_progress: Optional[Queue] = None,
    stop_flag: Optional[StopFlag] = None,
    log=log_event,
    use_subprocess: bool = False,
    capture_timeout: float = 2.0,
    retry_count: int = 0,
    guards: Optional["CaptureGuards"] = None,
    on_retry_decision: Optional[Callable[[int, str], bool]] = None,
    initial_focus_click: Optional[Callable[[], None]] = None,
) -> None:
    """Capture loop with optional subprocess timeout and retry."""
    on_progress = on_progress or Queue()
    stop_flag = stop_flag or StopFlag()

    log(project_dir, "info", "Capture run started", f"count={count}, wait={wait_seconds}")

    # Initial wait before first capture (for user preparation)
    if wait_seconds > 0:
        log(project_dir, "debug", "Initial wait", f"seconds={wait_seconds}")
        remaining = max(0.0, wait_seconds)
        slice_len = min(0.05, remaining) if remaining > 0 else 0.0
        while remaining > 0:
            if stop_flag.wait(slice_len):
                log(project_dir, "info", "Stopped during initial wait", "")
                on_progress.put(("done",))
                return
            remaining -= slice_len

    # Initial focus click to activate the target window
    if initial_focus_click:
        log(project_dir, "debug", "Initial focus click", "Activating target window")
        try:
            initial_focus_click()
            time.sleep(0.3)  # Wait for focus to be restored
        except Exception as exc:  # noqa: BLE001
            log(project_dir, "warning", "Initial focus click failed", str(exc))

    for idx in range(1, count + 1):
        if stop_flag.is_set():
            log(project_dir, "info", "Stopped by user", f"seq={idx}")
            break

        dest = next_filename(project_dir, output_pattern, idx)
        log(project_dir, "debug", "Capturing frame", f"seq={idx}, dest={dest.name}")

        attempts = retry_count + 1
        success = False
        for attempt in range(1, attempts + 1):
            failed = False
            error_reason = "Capture failed"
            try:
                if use_subprocess and capture_func_proc is not None:
                    proc = multiprocessing.Process(target=capture_func_proc, args=(rect, dest))
                    proc.start()
                    proc.join(capture_timeout)
                    if proc.is_alive():
                        log(project_dir, "error", "Capture process timeout", f"seq={idx} attempt={attempt}")
                        proc.terminate()
                        proc.join()
                        failed = True
                        error_reason = "Capture timeout"
                    elif proc.exitcode not in (0, None):
                        failed = True
                        error_reason = f"Capture process failed ({proc.exitcode})"
                else:
                    cap_thread = threading.Thread(target=capture_func_thread, args=(rect, dest, stop_flag), daemon=True)
                    cap_thread.start()
                    start_wait = time.monotonic()
                    while cap_thread.is_alive():
                        elapsed = time.monotonic() - start_wait
                        remaining = max(0.0, capture_timeout - elapsed)
                        tick = min(0.05, remaining) if remaining > 0 else 0.01
                        if stop_flag.wait(tick):
                            log(project_dir, "info", "Stopped during capture", f"seq={idx}")
                            break
                        if remaining <= 0:
                            break
                    cap_thread.join(timeout=0.2)
                    if cap_thread.is_alive():
                        log(project_dir, "error", "Capture thread hung", f"seq={idx}")
                        failed = True
                        error_reason = "Capture thread hung"
                if stop_flag.is_set():
                    failed = True
                    error_reason = "Stopped"
                if guards and not use_subprocess and not failed:
                    # only thread path returns a file to inspect
                    should_stop, reason = guards.check(dest, is_black=False)
                    if should_stop:
                        log(project_dir, "warning", "Guard stop", f"seq={idx} reason={reason}")
                        error_reason = reason
                        failed = True
                if not failed:
                    on_progress.put(("progress", idx))
                    success = True
                    break
            except Exception as exc:  # noqa: BLE001
                log(project_dir, "error", "Capture failed", str(exc))
                failed = True
                error_reason = str(exc)
            if failed:
                if attempt < attempts and not stop_flag.is_set():
                    retry_ok = True
                    if on_retry_decision:
                        retry_ok = on_retry_decision(attempt)
                    if retry_ok:
                        log(project_dir, "warning", "Retrying capture", f"seq={idx} attempt={attempt}")
                        continue
                on_progress.put(("error", idx, error_reason))
                stop_flag.stop()
                break

        if not success:
            break

        if stop_flag.is_set():
            log(project_dir, "info", "Stopped after capture", f"seq={idx}")
            break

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
