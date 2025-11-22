"""Persist simple project-level settings (JSON)."""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional


@dataclass
class Settings:
    capture_count: int = 10
    wait_seconds: float = 2.0
    page_mode: str = "click"  # "key" or "click"
    page_key: str = "right"
    click_x: int = 0
    click_y: int = 0
    focus_restore: bool = False  # Not recommended (may click buttons/links in center)
    retry_count: int = 0
    use_subprocess: bool = True
    capture_timeout: float = 2.0
    retry_count: int = 0


def settings_path(project_dir: Path) -> Path:
    return project_dir / "settings.json"


def load_settings(project_dir: Path) -> Settings:
    path = settings_path(project_dir)
    if not path.exists():
        return Settings()
    try:
        data = json.loads(path.read_text())
        return Settings(**{**asdict(Settings()), **data})
    except Exception:
        return Settings()


def save_settings(project_dir: Path, settings: Settings) -> None:
    path = settings_path(project_dir)
    try:
        path.write_text(json.dumps(asdict(settings), ensure_ascii=False, indent=2))
    except Exception:
        pass
