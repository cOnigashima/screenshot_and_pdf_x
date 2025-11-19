import sys
import time
from pathlib import Path
from queue import Queue

# Add src to path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from capture.worker import run_capture
from capture.state import StopFlag


def dummy_capture(rect, dest, stop_flag):
    import time

    dest.write_bytes(b"test")
    # simulate slower capture with cooperative checks every 50ms (~0.5s total)
    for _ in range(10):
        if stop_flag.is_set():
            return
        time.sleep(0.05)


def test_stop_latency_under_half_second(tmp_path: Path):
    stop_flag = StopFlag()
    q = Queue()

    start = time.monotonic()

    # trigger stop after 0.1s in another thread
    import threading

    def stopper():
        time.sleep(0.1)
        stop_flag.stop()

    threading.Thread(target=stopper, daemon=True).start()

    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=5,
        wait_seconds=1.0,
        page_advance=lambda: None,
        capture_func_thread=dummy_capture,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=stop_flag,
        use_subprocess=False,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 0.5
