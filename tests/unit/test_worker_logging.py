from pathlib import Path
from queue import Queue

from capture.state import StopFlag
from capture.worker import run_capture


def test_run_capture_emits_progress_and_logs(tmp_path: Path) -> None:
    logs: list[tuple[str, str]] = []

    def log_stub(project_dir, level, message, detail=None, logger=None):
        logs.append((level, message if detail is None else f"{message} | {detail}"))
        return message

    q: Queue = Queue()
    stop_flag = StopFlag()
    page_calls = {"count": 0}

    def capture(rect, dest: Path, stop):
        dest.write_bytes(b"ok")
        if stop.is_set():
            return

    def page_advance():
        page_calls["count"] += 1

    run_capture(
        project_dir=tmp_path,
        output_pattern="page_%04d.png",
        rect=(0, 0, 10, 10),
        count=2,
        wait_seconds=0.0,
        page_advance=page_advance,
        capture_func_thread=capture,
        capture_func_proc=None,
        on_progress=q,
        stop_flag=stop_flag,
        log=log_stub,
        use_subprocess=False,
    )

    events = []
    while not q.empty():
        events.append(q.get())

    assert ("progress", 1) in events and ("progress", 2) in events
    assert ("done",) in events
    assert page_calls["count"] == 2
    assert any("Capture run started" in msg for _, msg in logs)
    assert any("Capture run ended" in msg for _, msg in logs)
