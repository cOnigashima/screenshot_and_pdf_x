from pathlib import Path

from capture.naming import next_filename


def test_next_filename_simple(tmp_path: Path) -> None:
    """Test simple sequential filename generation."""
    p = next_filename(tmp_path, "page_%04d.png", 1)
    assert p.name == "page_0001.png"


def test_next_filename_sequence(tmp_path: Path) -> None:
    """Test filename generation with different sequence numbers."""
    p1 = next_filename(tmp_path, "page_%04d.png", 1)
    assert p1.name == "page_0001.png"
    p1.touch()

    p2 = next_filename(tmp_path, "page_%04d.png", 2)
    assert p2.name == "page_0002.png"


def test_next_filename_raises_on_existing(tmp_path: Path) -> None:
    """Test that FileExistsError is raised if file already exists."""
    target = tmp_path / "page_0001.png"
    target.touch()
    try:
        next_filename(tmp_path, "page_%04d.png", 1)
    except FileExistsError:
        return
    assert False, "expected FileExistsError"


def test_next_filename_without_extension(tmp_path: Path) -> None:
    """Test filename generation without extension."""
    p = next_filename(tmp_path, "page_%04d", 1)
    assert p.name == "page_0001"
