from pathlib import Path
from queue import Queue

from capture.worker import run_capture
from capture.state import StopFlag


def test_run_capture_logs_and_finishes(tmp_path: Path):
    log_entries = []

    def log_stub(project_dir, level, message, detail=None):
        log_entries.append((level, message))

    def cap(rect, dest, stop_flag):
        dest.write_bytes(b"ok")

    q = Queue()
    stop = StopFlag()
    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=1,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func=cap,
        on_progress=q,
        stop_flag=stop,
        log=log_stub,
    )
    assert any(msg == "Capture run ended" for _, msg in log_entries)
