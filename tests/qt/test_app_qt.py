"""Tests for minimal Qt application window."""

from PySide6.QtWidgets import QApplication

# Import from src/ (assuming PYTHONPATH is set correctly for tests)
import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from app_qt import MainWindow


def test_qapplication_creation(qapp):
    """Test that QApplication can be created."""
    assert qapp is not None
    assert isinstance(qapp, QApplication)


def test_main_window_creation(qtbot):
    """Test that MainWindow can be created and shown."""
    window = MainWindow()
    qtbot.addWidget(window)
    assert window is not None
    assert window.windowTitle() == "Screenshot & PDF X"


def test_window_properties(qtbot):
    """Test window size and title properties."""
    window = MainWindow()
    qtbot.addWidget(window)

    # Check title
    assert window.windowTitle() == "Screenshot & PDF X"

    # Check size (resize sets the window size)
    assert window.width() == 640
    assert window.height() == 720
