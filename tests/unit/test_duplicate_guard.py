from pathlib import Path

from capture.duplicate_guard import DuplicateGuard


def test_duplicate_and_black_heuristic(tmp_path: Path):
    g = DuplicateGuard()
    f1 = tmp_path / "a.png"
    f2 = tmp_path / "b.png"
    f1.write_bytes(b"same")
    f2.write_bytes(b"same")

    assert g.check(f1, is_black=False) is False
    # duplicate hash triggers
    assert g.check(f2, is_black=False) is True


def test_black_requires_two_frames(tmp_path: Path):
    g = DuplicateGuard()
    f1 = tmp_path / "a.png"
    f2 = tmp_path / "b.png"
    f1.write_bytes(b"x")
    f2.write_bytes(b"y")
    assert g.check(f1, is_black=True) is False
    assert g.check(f2, is_black=True) is True
