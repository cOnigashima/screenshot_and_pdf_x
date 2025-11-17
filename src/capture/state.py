"""Capture state model and emergency stop flag."""

from __future__ import annotations

import threading
from dataclasses import dataclass


@dataclass
class CaptureStatus:
    total: int
    current: int = 0
    running: bool = False
    stopped: bool = False
    error: str | None = None


class StopFlag:
    def __init__(self) -> None:
        self._flag = threading.Event()

    def stop(self) -> None:
        self._flag.set()

    def is_set(self) -> bool:
        return self._flag.is_set()

    def wait(self, timeout: float) -> bool:
        """Wait with timeout; return True if stop requested during wait."""
        return self._flag.wait(timeout)
