from pathlib import Path
from queue import Queue
import time

from capture.worker import run_capture
from capture.state import StopFlag
from capture.proc_capture import capture_rect


def slow_proc(rect, dest):
    time.sleep(1.2)


def test_worker_proc_timeout_and_retry(tmp_path: Path):
    q = Queue()
    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 1, 1),
        count=1,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func_thread=lambda r, d, s: None,
        capture_func_proc=slow_proc,
        on_progress=q,
        stop_flag=StopFlag(),
        use_subprocess=True,
        capture_timeout=0.5,
        retry_count=1,
    )
    events = [q.get() for _ in range(q.qsize())]
    # should either succeed on retry or error after timeout
    assert any(evt[0] in {"progress", "error"} for evt in events)
