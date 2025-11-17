import time
from pathlib import Path
from queue import Queue

from capture.state import StopFlag
from capture.worker import run_capture


def slow_proc(rect, dest: Path):
    time.sleep(1.0)


def test_subprocess_timeout_puts_error(tmp_path: Path) -> None:
    q = Queue()
    stop = StopFlag()

    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=1,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func_thread=lambda r, d, s: None,
        capture_func_proc=slow_proc,
        on_progress=q,
        stop_flag=stop,
        use_subprocess=True,
        capture_timeout=0.2,
    )

    events = []
    while not q.empty():
        events.append(q.get())

    assert ("error", 1, "Capture timeout") in events
    assert stop.is_set()
