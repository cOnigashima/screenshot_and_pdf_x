import sys
import threading
from pathlib import Path

from utils.error_hook import install_global_error_hook


def test_global_error_hook_logs(tmp_path: Path, capsys):
    install_global_error_hook(tmp_path)

    # Simulate main thread exception
    try:
        raise ValueError("boom")
    except ValueError as exc:
        sys.excepthook(exc.__class__, exc, exc.__traceback__)

    log_file = tmp_path / "logs" / "app.log"
    assert log_file.exists()
    content = log_file.read_text()
    assert "Uncaught exception" in content
    assert "boom" in content


def test_thread_error_hook_logs(tmp_path: Path):
    install_global_error_hook(tmp_path)

    def worker():
        raise RuntimeError("thread boom")

    t = threading.Thread(target=worker, name="err_thr")
    t.start()
    t.join()

    log_file = tmp_path / "logs" / "app.log"
    assert log_file.exists()
    content = log_file.read_text()
    assert "thread boom" in content
    assert "Thread exception" in content
