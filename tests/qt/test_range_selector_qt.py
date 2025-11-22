"""Tests for Qt RangeSelector."""

import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtCore import Qt, QPoint, QRect, QPointF
from PySide6.QtWidgets import QApplication
from gui.range_selector import RangeSelector, select_range
from utils.scale_qt import detect_scale_qt
from utils.scale import ScaleInfo


def test_range_selector_creation(qtbot):
    """Test that RangeSelector can be created."""
    selector = RangeSelector()
    qtbot.addWidget(selector)

    assert selector is not None
    assert not selector.isFullScreen()
    expected_geom = QApplication.instance().primaryScreen().virtualGeometry()
    assert selector.geometry() == expected_geom
    # Translucency is handled via painting, so window opacity stays 1.0
    assert abs(selector.windowOpacity() - 1.0) < 0.01
    assert selector.testAttribute(Qt.WA_TranslucentBackground)


def test_fullscreen_display(qtbot):
    """Test that RangeSelector displays fullscreen."""
    selector = RangeSelector()
    qtbot.addWidget(selector)

    # Fullscreen flag should NOT be set (macOS shouldn't create a new Space)
    assert not selector.isFullScreen()
    # Window flags should include frameless and stay on top
    flags = selector.windowFlags()
    assert flags & Qt.FramelessWindowHint
    assert flags & Qt.WindowStaysOnTopHint


def test_escape_cancel(qtbot):
    """Test that Esc key cancels selection."""
    selector = RangeSelector()
    qtbot.addWidget(selector)

    # Initially not cancelled
    assert not selector.cancelled
    assert selector.result_rect_global is None

    # Press Escape
    qtbot.keyPress(selector, Qt.Key_Escape)

    # Should be cancelled
    assert selector.cancelled
    assert selector.get_result() is None


def test_coordinate_system(qtbot):
    """Test that get_result() returns logical coordinates."""
    selector = RangeSelector()
    qtbot.addWidget(selector)

    # Simulate drag
    start = QPoint(100, 100)
    end = QPoint(300, 200)

    # Mouse press
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtCore import QEvent

    press_event = QMouseEvent(
        QEvent.MouseButtonPress,
        start,
        QPointF(start),
        QPointF(start),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mousePressEvent(press_event)

    # Mouse move
    move_event = QMouseEvent(
        QEvent.MouseMove,
        end,
        QPointF(end),
        QPointF(end),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mouseMoveEvent(move_event)

    # Mouse release
    release_event = QMouseEvent(
        QEvent.MouseButtonRelease,
        end,
        QPointF(end),
        QPointF(end),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mouseReleaseEvent(release_event)

    # Get result
    result = selector.get_result()
    assert result is not None
    x, y, w, h = result

    # Check coordinates (logical)
    # QRect.normalized() may include the endpoint, so width could be 200 or 201
    assert x == 100
    assert y == 100
    assert 200 <= w <= 201  # Allow for QRect endpoint handling
    assert 100 <= h <= 101


def test_scale_consistency(qtbot):
    """Test that scale detection works with RangeSelector."""
    selector = RangeSelector()
    qtbot.addWidget(selector)

    # Detect scale
    scale = detect_scale_qt(selector)

    assert isinstance(scale, ScaleInfo)
    assert scale.logical_to_physical > 0
    assert scale.physical_to_logical > 0
    # Reciprocal relationship
    assert abs(scale.logical_to_physical * scale.physical_to_logical - 1.0) < 0.01


def test_drag_rectangle_drawing(qtbot):
    """Test that dragging updates the rectangle."""
    selector = RangeSelector()
    qtbot.addWidget(selector)

    # Initially no drag
    assert selector.start_pos is None
    assert selector.current_pos is None

    # Simulate mouse press
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtCore import QEvent

    start = QPoint(50, 50)
    press_event = QMouseEvent(
        QEvent.MouseButtonPress,
        start,
        QPointF(start),
        QPointF(start),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mousePressEvent(press_event)

    # Should set start position
    assert selector.start_pos == start
    assert selector.current_pos == start

    # Simulate mouse move
    end = QPoint(150, 100)
    move_event = QMouseEvent(
        QEvent.MouseMove,
        end,
        QPointF(end),
        QPointF(end),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mouseMoveEvent(move_event)

    # Should update current position
    assert selector.current_pos == end


def test_global_coordinates_include_offset(qtbot):
    """Selection should return global coordinates even if overlay is offset."""
    geometry = QRect(200, 300, 800, 600)
    selector = RangeSelector(virtual_geometry=geometry)
    selector.setAttribute(Qt.WA_DeleteOnClose, False)
    qtbot.addWidget(selector)

    from PySide6.QtGui import QMouseEvent
    from PySide6.QtCore import QEvent

    start_local = QPoint(10, 20)
    end_local = QPoint(110, 220)
    start_global = QPointF(geometry.x() + start_local.x(), geometry.y() + start_local.y())
    end_global = QPointF(geometry.x() + end_local.x(), geometry.y() + end_local.y())

    press_event = QMouseEvent(
        QEvent.MouseButtonPress,
        start_local,
        QPointF(start_local),
        start_global,
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mousePressEvent(press_event)

    move_event = QMouseEvent(
        QEvent.MouseMove,
        end_local,
        QPointF(end_local),
        end_global,
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mouseMoveEvent(move_event)

    release_event = QMouseEvent(
        QEvent.MouseButtonRelease,
        end_local,
        QPointF(end_local),
        end_global,
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier
    )
    selector.mouseReleaseEvent(release_event)

    result = selector.get_result()
    assert result is not None
    x, y, w, h = result

    assert x == geometry.x() + start_local.x()
    assert y == geometry.y() + start_local.y()
    expected_w = end_local.x() - start_local.x()
    expected_h = end_local.y() - start_local.y()
    assert expected_w <= w <= expected_w + 1
    assert expected_h <= h <= expected_h + 1
