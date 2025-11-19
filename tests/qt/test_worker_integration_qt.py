"""Integration tests for worker with StopFlagQt.

These tests verify that StopFlagQt is fully compatible with capture.worker.start_worker()
and that the stop mechanism works correctly in real capture scenarios.
"""

import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

import time
from queue import Queue
from utils.stop_flag_qt import StopFlagQt
from capture.worker import start_worker


def test_worker_with_stop_flag_qt_single_capture(qtbot, tmp_path):
    """Test that StopFlagQt works with start_worker (single capture)."""
    stop_flag = StopFlagQt()
    queue = Queue()

    # Track captures
    captured = []

    def stub_capture_func_thread(rect, dest, stop_flag):
        """Stub capture function that records the call."""
        captured.append(dest)
        # Simulate quick capture
        time.sleep(0.05)
        # Create dummy file
        dest.write_text("dummy")

    def stub_page_advance():
        """Stub page advance (no-op)."""
        pass

    # Start worker with 1 capture
    rect = (0, 0, 100, 100)
    worker_thread = start_worker(
        tmp_path,
        "page_%04d.png",
        rect,
        count=1,  # Single capture
        wait_seconds=0.1,
        page_advance=stub_page_advance,
        capture_func_thread=stub_capture_func_thread,
        capture_func_proc=None,
        on_progress=queue,
        stop_flag=stop_flag,
        use_subprocess=False,
        capture_timeout=2.0,
    )

    # Wait for completion
    worker_thread.join(timeout=5.0)

    # Should complete successfully
    assert not worker_thread.is_alive()
    assert len(captured) == 1

    # Check queue messages
    messages = []
    while not queue.empty():
        messages.append(queue.get())

    # Should have progress and done messages
    assert ("progress", 1) in messages
    assert ("done",) in messages


def test_worker_with_stop_flag_qt_early_stop(qtbot, tmp_path):
    """Test that stop() interrupts worker correctly."""
    stop_flag = StopFlagQt()
    queue = Queue()

    captured = []

    def stub_capture_func_thread(rect, dest, stop_flag):
        """Stub capture that checks stop flag."""
        if stop_flag.is_set():
            return
        captured.append(dest)
        time.sleep(0.05)
        dest.write_text("dummy")

    def stub_page_advance():
        """Stub page advance."""
        pass

    # Start worker with 10 captures
    rect = (0, 0, 100, 100)
    worker_thread = start_worker(
        tmp_path,
        "page_%04d.png",
        rect,
        count=10,  # Multiple captures
        wait_seconds=0.2,  # Slow wait
        page_advance=stub_page_advance,
        capture_func_thread=stub_capture_func_thread,
        capture_func_proc=None,
        on_progress=queue,
        stop_flag=stop_flag,
        use_subprocess=False,
        capture_timeout=2.0,
    )

    # Wait a bit then stop
    time.sleep(0.3)
    start_stop = time.monotonic()
    stop_flag.stop()

    # Wait for worker to finish
    worker_thread.join(timeout=2.0)
    elapsed = time.monotonic() - start_stop

    # Should stop within 0.5s
    assert elapsed < 0.5, f"Stop took {elapsed}s, expected <0.5s"
    assert not worker_thread.is_alive()

    # Should have captured less than 10
    assert len(captured) < 10, "Should have stopped early"


def test_worker_stop_flag_qt_wait_compatibility(qtbot, tmp_path):
    """Test that stop_flag.wait() is called without AttributeError."""
    stop_flag = StopFlagQt()
    queue = Queue()

    wait_called = []

    def stub_capture_func_thread(rect, dest, stop_flag):
        """Stub capture that uses wait()."""
        # This would cause AttributeError if wait() is missing
        result = stop_flag.wait(0.01)
        wait_called.append(result)
        dest.write_text("dummy")

    def stub_page_advance():
        pass

    rect = (0, 0, 100, 100)
    worker_thread = start_worker(
        tmp_path,
        "page_%04d.png",
        rect,
        count=1,
        wait_seconds=0.1,
        page_advance=stub_page_advance,
        capture_func_thread=stub_capture_func_thread,
        capture_func_proc=None,
        on_progress=queue,
        stop_flag=stop_flag,
        use_subprocess=False,
        capture_timeout=2.0,
    )

    worker_thread.join(timeout=5.0)

    # Should complete without AttributeError
    assert not worker_thread.is_alive()
    assert len(wait_called) == 1
    # Should return False (timeout)
    assert wait_called[0] is False


def test_worker_stop_flag_qt_signal_emission(qtbot, tmp_path):
    """Test that Qt Signal is emitted when stop() is called."""
    stop_flag = StopFlagQt()
    queue = Queue()

    # Track signal emission
    signal_received = []

    def on_stopped():
        signal_received.append(True)

    stop_flag.stopped.connect(on_stopped)

    def stub_capture_func_thread(rect, dest, stop_flag):
        time.sleep(0.05)
        dest.write_text("dummy")

    def stub_page_advance():
        pass

    rect = (0, 0, 100, 100)
    worker_thread = start_worker(
        tmp_path,
        "page_%04d.png",
        rect,
        count=5,
        wait_seconds=0.2,
        page_advance=stub_page_advance,
        capture_func_thread=stub_capture_func_thread,
        capture_func_proc=None,
        on_progress=queue,
        stop_flag=stop_flag,
        use_subprocess=False,
        capture_timeout=2.0,
    )

    # Stop after a bit
    time.sleep(0.3)
    stop_flag.stop()

    # Wait for worker
    worker_thread.join(timeout=2.0)

    # Signal should have been emitted
    assert len(signal_received) == 1
