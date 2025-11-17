from pathlib import Path

from utils.logging import format_log_message, get_logger, log_event


class DummyLogger:
    def __init__(self) -> None:
        self.records: list[tuple[str, str]] = []

    def debug(self, msg: str) -> None:
        self.records.append(("DEBUG", msg))

    def info(self, msg: str) -> None:
        self.records.append(("INFO", msg))

    def warning(self, msg: str) -> None:
        self.records.append(("WARNING", msg))

    def error(self, msg: str) -> None:
        self.records.append(("ERROR", msg))


def test_log_file_created(tmp_path: Path):
    log_event(tmp_path, "info", "hello world")
    log_file = tmp_path / "logs" / "app.log"
    content = log_file.read_text()
    assert "hello world" in content


def test_format_log_message_pure() -> None:
    assert format_log_message("a") == "a"
    assert format_log_message("a", "b") == "a | b"


def test_log_event_accepts_injected_logger(tmp_path: Path):
    dummy = DummyLogger()
    result = log_event(tmp_path, "debug", "msg", "details", logger=dummy)
    assert result == "msg | details"
    assert dummy.records == [("DEBUG", "msg | details")]


def test_get_logger_uses_app_log_level(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("APP_LOG_LEVEL", "DEBUG")
    logger = get_logger(tmp_path)
    assert logger.level == 10  # logging.DEBUG
