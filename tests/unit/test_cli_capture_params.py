from pathlib import Path

from capture.cli_capture import capture_via_cli
from capture.cli_capture import Rect
import platform
import pytest


def test_cli_capture_unsupported_os(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    with pytest.raises(RuntimeError):
        capture_via_cli((0, 0, 10, 10), tmp_path / "out.png")


def test_cli_capture_windows_not_impl(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(platform, "system", lambda: "Windows")
    with pytest.raises(RuntimeError):
        capture_via_cli((0, 0, 10, 10), tmp_path / "out.png")
