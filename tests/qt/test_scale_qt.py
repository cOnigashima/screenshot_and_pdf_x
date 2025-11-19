"""Tests for Qt-specific scale detection."""

from PySide6.QtWidgets import QWidget

import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from utils.scale_qt import detect_scale_qt
from utils.scale import ScaleInfo


def test_detect_scale_qt(qtbot):
    """Test that detect_scale_qt returns valid ScaleInfo from devicePixelRatio()."""
    widget = QWidget()
    qtbot.addWidget(widget)

    scale_info = detect_scale_qt(widget)

    assert isinstance(scale_info, ScaleInfo)
    assert scale_info.logical_to_physical > 0
    assert scale_info.physical_to_logical > 0

    # Check inverse relationship
    assert abs(scale_info.logical_to_physical * scale_info.physical_to_logical - 1.0) < 0.001


def test_scale_info_compatibility(qtbot):
    """Test that Qt version returns same ScaleInfo type as Tkinter version."""
    # Create a widget for Qt
    widget = QWidget()
    qtbot.addWidget(widget)
    qt_scale = detect_scale_qt(widget)

    # Verify it returns ScaleInfo (same type used by Tkinter version)
    assert isinstance(qt_scale, ScaleInfo)

    # Verify it has the expected attributes
    assert hasattr(qt_scale, 'logical_to_physical')
    assert hasattr(qt_scale, 'physical_to_logical')

    # The ScaleInfo type is the same dataclass used by both Tk and Qt
    assert ScaleInfo.__name__ == 'ScaleInfo'


def test_scale_qt_positive_ratio(qtbot):
    """Test that devicePixelRatio is always positive."""
    widget = QWidget()
    qtbot.addWidget(widget)

    scale_info = detect_scale_qt(widget)

    # Ratio should be >= 1.0 on most displays (2.0 on Retina)
    assert scale_info.logical_to_physical >= 1.0
    assert scale_info.physical_to_logical <= 1.0
