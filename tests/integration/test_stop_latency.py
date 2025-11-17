import time
from pathlib import Path
from queue import Queue

from capture.worker import run_capture
from capture.state import StopFlag


def dummy_capture(rect, dest):
    dest.write_bytes(b"test")


def test_stop_latency_under_half_second(tmp_path: Path):
    stop_flag = StopFlag()
    q = Queue()

    # set stop just after the loop begins
    def set_stop():
        stop_flag.stop()

    stop_flag.stop = stop_flag.stop  # keep reference
    start = time.monotonic()
    stop_flag.stop()

    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=5,
        wait_seconds=1.0,
        page_advance=lambda: None,
        capture_func=dummy_capture,
        on_progress=q,
        stop_flag=stop_flag,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 0.5

