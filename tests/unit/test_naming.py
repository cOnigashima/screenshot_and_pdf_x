from pathlib import Path

from capture.naming import next_filename


def test_next_filename_creates_unique(tmp_path: Path) -> None:
    p = next_filename(tmp_path, "page_%04d.png", 1)
    assert p.name == "page_0001.png"


def test_next_filename_raises_on_existing(tmp_path: Path) -> None:
    target = tmp_path / "page_0001.png"
    target.touch()
    try:
        next_filename(tmp_path, "page_%04d.png", 1)
    except FileExistsError:
        return
    assert False, "expected FileExistsError"
