"""Tests for Qt Signal-based StopFlag."""

import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from utils.stop_flag_qt import StopFlagQt


def test_stop_flag_qt_signal(qtbot):
    """Test that stopped Signal is emitted when stop() is called."""
    stop_flag = StopFlagQt()

    # Track signal emission
    signal_received = []

    def on_stopped():
        signal_received.append(True)

    stop_flag.stopped.connect(on_stopped)

    # Initially not set
    assert not stop_flag.is_set()
    assert len(signal_received) == 0

    # Call stop()
    stop_flag.stop()

    # Signal should be emitted
    assert stop_flag.is_set()
    assert len(signal_received) == 1


def test_stop_flag_qt_is_set():
    """Test is_set() method."""
    stop_flag = StopFlagQt()

    # Initially False
    assert not stop_flag.is_set()

    # After stop(), True
    stop_flag.stop()
    assert stop_flag.is_set()

    # Multiple calls to stop() should be idempotent
    stop_flag.stop()
    assert stop_flag.is_set()


def test_stop_flag_qt_reset():
    """Test reset() method."""
    stop_flag = StopFlagQt()

    # Set then reset
    stop_flag.stop()
    assert stop_flag.is_set()

    stop_flag.reset()
    assert not stop_flag.is_set()
