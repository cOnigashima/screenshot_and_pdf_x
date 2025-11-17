"""Lightweight per-project logging helper with test-friendly formatting."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional


def get_logger(project_dir: Path, name: str = "app") -> logging.Logger:
    log_dir = project_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"{name}-{project_dir.name}")
    if not logger.handlers:
        level_name = os.environ.get("APP_LOG_LEVEL", "INFO").upper()
        logger.setLevel(getattr(logging, level_name, logging.INFO))
        logger.propagate = False

        fh = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger


def format_log_message(message: str, detail: Optional[str] = None) -> str:
    """Pure helper for deterministic message formatting (easy to test)."""
    return message if detail is None else f"{message} | {detail}"


def log_event(
    project_dir: Path,
    level: str,
    message: str,
    detail: Optional[str] = None,
    logger: Optional[logging.Logger] = None,
) -> str:
    """Write an event to the per-project log and return the formatted message.

    A logger can be injected (useful for tests) to avoid filesystem side effects.
    """

    text = format_log_message(message, detail)
    target = logger or get_logger(project_dir)
    lvl = level.lower()

    if lvl == "debug":
        target.debug(text)
    elif lvl == "warning":
        target.warning(text)
    elif lvl == "error":
        target.error(text)
    else:
        target.info(text)
    return text
