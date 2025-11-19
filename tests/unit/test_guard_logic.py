from pathlib import Path

from capture.guard_logic import CaptureGuards


def test_guard_duplicate_resets_between_runs(tmp_path: Path):
    guard = CaptureGuards()
    img1 = tmp_path / "a.png"
    img1.write_bytes(b"x")
    img2 = tmp_path / "b.png"
    img2.write_bytes(b"x")  # same content -> duplicate

    should_stop1, _ = guard.check(img1, is_black=False)
    should_stop2, _ = guard.check(img2, is_black=False)
    assert should_stop1 is False
    assert should_stop2 is True

    guard.reset()
    img3 = tmp_path / "c.png"
    img3.write_bytes(b"x")
    should_stop3, _ = guard.check(img3, is_black=False)
    assert should_stop3 is False
