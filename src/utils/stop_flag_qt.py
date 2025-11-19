"""Qt Signal-based stop flag for immediate UI responsiveness.

This replaces the threading.Event-based StopFlag with a Qt Signal version
that provides <0.5s stop response time (faster than QTimer polling).
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class StopFlagQt(QObject):
    """Stop flag using Qt Signal for immediate notification.

    Maintains the same interface as the threading.Event-based StopFlag,
    but adds a Signal that fires immediately when stop() is called.

    Usage:
        stop_flag = StopFlagQt()
        stop_flag.stopped.connect(self.on_stopped)

        # In worker or timer
        if stop_flag.is_set():
            return

        # To stop
        stop_flag.stop()  # Immediately emits stopped Signal
    """

    # Signal emitted when stop() is called
    stopped = Signal()

    def __init__(self):
        super().__init__()
        self._is_set = False

    def stop(self) -> None:
        """Set the stop flag and emit the stopped Signal immediately."""
        if not self._is_set:
            self._is_set = True
            self.stopped.emit()

    def is_set(self) -> bool:
        """Check if stop has been requested."""
        return self._is_set

    def reset(self) -> None:
        """Reset the stop flag (useful for starting a new capture)."""
        self._is_set = False
