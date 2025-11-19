import sys
from pathlib import Path
from queue import Queue

# Add src to path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from capture.state import StopFlag
from capture.worker import run_capture


def test_two_page_run_creates_files(tmp_path: Path):
    created = []

    def capture(rect, dest: Path, stop_flag):
        dest.write_bytes(b"ok")
        created.append(dest.name)

    q = Queue()
    stop = StopFlag()

    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=2,
        wait_seconds=0.0,
        page_advance=lambda: None,
        capture_func_thread=capture,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=stop,
        use_subprocess=False,
    )

    events = []
    while not q.empty():
        events.append(q.get())

    assert ("progress", 1) in events and ("progress", 2) in events
    assert ("done",) in events
    assert sorted(created) == ["page_0001.png", "page_0002.png"]
