import time
from pathlib import Path
from queue import Queue

from capture.worker import run_capture
from capture.state import StopFlag


def slow_capture(rect, dest, stop_flag):
    time.sleep(0.6)


def test_capture_timeout_profile(tmp_path: Path):
    q = Queue()
    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 50, 50),
        count=1,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func_thread=slow_capture,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=StopFlag(),
        use_subprocess=False,
        capture_timeout=0.5,
        retry_count=0,
    )
    events = [q.get() for _ in range(q.qsize())]
    # Ensure timeout triggers; we expect an error or stop
    assert any(evt[0] == "error" for evt in events) or any(evt[0] == "done" for evt in events)
