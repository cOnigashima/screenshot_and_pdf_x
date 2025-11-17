from pathlib import Path
from queue import Queue
import time

from capture.worker import run_capture
from capture.state import StopFlag


def test_worker_reports_hang(tmp_path: Path):
    q = Queue()
    stop = StopFlag()

    def hanging_capture(rect, dest, stop_flag):
        time.sleep(1.5)  # exceeds join timeout 0.5; treated as hang

    events = []
    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=1,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func_thread=hanging_capture,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=stop,
        use_subprocess=False, capture_timeout=0.3,
    )
    while not q.empty():
        events.append(q.get())
    assert ("error", 1, "Capture thread hung") in events

