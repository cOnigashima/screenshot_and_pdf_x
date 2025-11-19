from pathlib import Path

from utils.disk_check import estimate_required_bytes, has_enough_space
from utils.disk_check import estimate_png_bytes_from_rect


def test_estimate_required_bytes():
    assert estimate_required_bytes(1000, 3) == 3000
    assert estimate_required_bytes(-1, 3) == 0
    assert estimate_required_bytes(1000, 0) == 0


def test_has_enough_space_with_override(tmp_path: Path):
    assert has_enough_space(tmp_path, 1000, 5, safety_factor=1.0, free_bytes_override=10_000)
    assert not has_enough_space(tmp_path, 3000, 5, safety_factor=1.1, free_bytes_override=10_000)


def test_estimate_png_bytes_from_rect():
    assert estimate_png_bytes_from_rect(100, 100) == 100 * 100 * 3 * 1.1
    assert estimate_png_bytes_from_rect(0, 100) == 0
