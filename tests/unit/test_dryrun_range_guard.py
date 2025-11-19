from pathlib import Path

from capture.dry_run import _is_black, run_dry_run
from capture.guard_logic import CaptureGuards
from utils.permissions import PermissionResult


def test_is_black_detects_all_zero(monkeypatch):
    class DummyImg:
        def convert(self, _):
            return self

        def getextrema(self):
            return [(0, 0), (0, 0), (0, 0)]

    assert _is_black(DummyImg()) is True


def test_dry_run_permission_failure(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("capture.dry_run.all_required_permissions", lambda: PermissionResult(False, "no perm"))
    ok, path, black = run_dry_run(tmp_path, (0, 0, 1, 1))
    assert ok is False
    assert black is False
    assert not path.exists()


def test_guard_logic_stops_on_duplicate(tmp_path: Path):
    guard = CaptureGuards()
    img1 = tmp_path / "a.png"
    img2 = tmp_path / "b.png"
    img1.write_bytes(b"x")
    img2.write_bytes(b"x")  # identical content

    should_stop, _ = guard.check(img1, is_black=False)
    assert should_stop is False
    should_stop2, reason = guard.check(img2, is_black=False)
    assert should_stop2 is True
    assert "Duplicate" in reason
