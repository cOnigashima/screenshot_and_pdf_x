from pathlib import Path

from utils.logging import get_logger, log_event


def test_log_file_created(tmp_path: Path):
    logger = get_logger(tmp_path)
    log_event(tmp_path, "info", "hello")
    log_file = tmp_path / "logs" / "app.log"
    assert log_file.exists()
    content = log_file.read_text()
    assert "hello" in content
