"""Qt Signal-based stop flag for immediate UI responsiveness.

This wraps threading.Event to provide full worker compatibility (including wait())
while adding a Qt Signal for immediate UI notification (<0.5s response time).
"""

from __future__ import annotations

import threading
from PySide6.QtCore import QObject, Signal


class StopFlagQt(QObject):
    """Stop flag using Qt Signal for immediate notification.

    Provides the same interface as threading.Event-based StopFlag (stop, is_set, wait),
    plus a Qt Signal that fires immediately when stop() is called.

    Thread-safe: Uses threading.Event internally for worker thread synchronization,
    while emitting Qt Signal for main thread UI updates.

    Usage:
        stop_flag = StopFlagQt()
        stop_flag.stopped.connect(self.on_stopped)  # Qt Signal for UI

        # In worker thread
        if stop_flag.wait(0.1):  # Returns True if stopped
            return

        # To stop (can be called from any thread)
        stop_flag.stop()  # Sets Event + emits Qt Signal
    """

    # Signal emitted when stop() is called
    stopped = Signal()

    def __init__(self):
        super().__init__()
        self._event = threading.Event()

    def stop(self) -> None:
        """Set the stop flag and emit the stopped Signal immediately.

        Thread-safe: Can be called from any thread.
        """
        if not self._event.is_set():
            self._event.set()
            self.stopped.emit()

    def is_set(self) -> bool:
        """Check if stop has been requested.

        Thread-safe: Can be called from any thread.
        """
        return self._event.is_set()

    def wait(self, timeout: float) -> bool:
        """Wait with timeout; return True if stop requested during wait.

        Thread-safe: Can be called from worker threads.

        Args:
            timeout: Maximum time to wait in seconds

        Returns:
            True if stop was requested during the wait, False if timeout
        """
        return self._event.wait(timeout)

    def reset(self) -> None:
        """Reset the stop flag (useful for starting a new capture).

        Thread-safe: Should be called from main thread before starting new capture.
        """
        self._event.clear()
