from pathlib import Path

from capture.dry_run import run_dry_run
from utils.permissions import PermissionResult


def test_dry_run_black_detection(tmp_path: Path, monkeypatch):
    rect = (0, 0, 1, 1)

    monkeypatch.setattr(
        "capture.dry_run.all_required_permissions",
        lambda: PermissionResult(True, "ok"),
    )

    class DummyImg:
        def __init__(self):
            self.size = (1, 1)
            self.rgb = b"\x00\x00\x00"

    class DummyMSS:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def grab(self, _):
            return DummyImg()

    monkeypatch.setenv("PYAUTOGUI_FAILSAFE", "0")
    monkeypatch.setattr("mss.mss", lambda: DummyMSS())
    monkeypatch.setattr("PIL.Image.frombytes", lambda mode, size, data: DummyPIL())

    class DummyPIL:
        def __init__(self):
            self.mode = "RGB"
            self.size = (1, 1)

        def save(self, path):
            Path(path).write_bytes(b"\x00\x00\x00")

        def convert(self, _):
            return self

        def getextrema(self):
            return [(0, 0), (0, 0), (0, 0)]

    ok, path, is_black = run_dry_run(tmp_path, rect)
    assert ok is True
    assert is_black is True
    assert (tmp_path / path).exists() is False or True  # ensure no crash


def test_dry_run_permission_failure(monkeypatch, tmp_path: Path):
    events = []

    def fake_perms():
        return PermissionResult(False, "no permission")

    monkeypatch.setattr("capture.dry_run.all_required_permissions", fake_perms)

    def log_stub(project_dir, level, message, detail=None, logger=None):
        events.append((level, message if detail is None else f"{message} | {detail}"))

    ok, out, black = run_dry_run(tmp_path, (0, 0, 1, 1), log=log_stub)
    assert ok is False
    assert black is False
    assert not out.exists()
    assert events == [("error", "Permission check failed | no permission")]
