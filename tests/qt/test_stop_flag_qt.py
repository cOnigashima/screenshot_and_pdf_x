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


def test_stop_flag_qt_wait():
    """Test wait() method (worker compatibility)."""
    stop_flag = StopFlagQt()

    # Wait should timeout and return False
    import time
    start = time.monotonic()
    result = stop_flag.wait(0.1)
    elapsed = time.monotonic() - start

    assert result is False  # Timeout
    assert 0.08 < elapsed < 0.15  # Approximately 0.1s

    # Now set the flag
    stop_flag.stop()

    # Wait should return immediately with True
    start = time.monotonic()
    result = stop_flag.wait(1.0)
    elapsed = time.monotonic() - start

    assert result is True  # Stopped
    assert elapsed < 0.05  # Immediate return


def test_stop_flag_qt_wait_during_wait():
    """Test that stop() interrupts wait()."""
    import threading
    import time

    stop_flag = StopFlagQt()

    # Track when wait() returns
    wait_returned = []

    def waiter():
        start = time.monotonic()
        result = stop_flag.wait(2.0)  # Long wait
        elapsed = time.monotonic() - start
        wait_returned.append((result, elapsed))

    # Start waiter thread
    thread = threading.Thread(target=waiter)
    thread.start()

    # Stop after 0.2s
    time.sleep(0.2)
    stop_flag.stop()

    # Wait for thread
    thread.join(timeout=1.0)

    # Should have returned early
    assert len(wait_returned) == 1
    result, elapsed = wait_returned[0]
    assert result is True  # Stopped
    assert 0.15 < elapsed < 0.5  # Early return (not full 2.0s)
