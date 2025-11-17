from pathlib import Path
from queue import Queue

from capture.worker import run_capture
from capture.state import StopFlag


def test_worker_thread_success_with_retry(tmp_path: Path):
    calls = {"cap": 0, "page": 0}

    def cap(rect, dest, stop):
        calls["cap"] += 1
        dest.write_bytes(b"ok")

    def page():
        calls["page"] += 1

    q = Queue()
    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 1, 1),
        count=2,
        wait_seconds=0.0,
        page_advance=page,
        capture_func_thread=cap,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=StopFlag(),
        use_subprocess=False,
        capture_timeout=1.0,
        retry_count=1,
    )
    assert calls["cap"] == 2
    assert calls["page"] == 2
    events = [q.get() for _ in range(q.qsize())]
    assert ("done",) in events


def test_worker_thread_timeout_error(tmp_path: Path):
    def cap(rect, dest, stop):
        import time
        time.sleep(1.2)

    q = Queue()
    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 1, 1),
        count=1,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func_thread=cap,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=StopFlag(),
        use_subprocess=False,
        capture_timeout=0.5,
        retry_count=0,
    )
    events = [q.get() for _ in range(q.qsize())]
    assert any(evt[0] == "error" for evt in events)

