"""Lightweight per-project logging helper."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional


def get_logger(project_dir: Path, name: str = "app") -> logging.Logger:
    log_dir = project_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"{name}-{project_dir.name}")
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        fh = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger


def log_event(project_dir: Path, level: str, message: str, detail: Optional[str] = None) -> None:
    logger = get_logger(project_dir)
    text = message if detail is None else f"{message} | {detail}"
    level = level.lower()
    if level == "debug":
        logger.debug(text)
    elif level == "warning":
        logger.warning(text)
    elif level == "error":
        logger.error(text)
    else:
        logger.info(text)

