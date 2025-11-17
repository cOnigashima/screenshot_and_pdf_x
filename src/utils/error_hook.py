"""Global exception hooks that log uncaught errors to the project log.

Install once per process after the project directory is known.
"""

from __future__ import annotations

import sys
import threading
import traceback
from pathlib import Path
from typing import Optional

from utils.logging import log_event


def _format_exc(exc_type, exc_value, exc_tb) -> str:
    return "".join(traceback.format_exception(exc_type, exc_value, exc_tb))


def install_global_error_hook(project_dir: Path) -> None:
    def handle(exc_type, exc_value, exc_tb):
        msg = _format_exc(exc_type, exc_value, exc_tb)
        log_event(project_dir, "error", "Uncaught exception", msg)

    def thread_handle(args: threading.ExceptHookArgs):
        msg = _format_exc(args.exc_type, args.exc_value, args.exc_traceback)
        log_event(project_dir, "error", f"Thread exception in {args.thread.name}", msg)

    sys.excepthook = handle
    threading.excepthook = thread_handle

