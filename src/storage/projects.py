"""Project and temp directory management."""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional


@dataclass
class Project:
    id: str
    temp_dir: Path
    status: str = "active"  # active|completed|canceled|error
    permission_state: str = "unknown"  # unknown|granted|denied
    preflight_passed_at: Optional[float] = None
    settings_snapshot: Optional[dict] = None


def create_project(base_dir: Optional[Path] = None) -> Project:
    temp_dir = Path(tempfile.mkdtemp(prefix="capproj_", dir=base_dir))
    proj_id = temp_dir.name
    return Project(id=proj_id, temp_dir=temp_dir)


def save_snapshot(project: Project, settings: dict) -> None:
    project.settings_snapshot = settings


def mark_status(project: Project, status: str) -> None:
    project.status = status


def cleanup_project(project: Project) -> None:
    if project.temp_dir.exists():
        shutil.rmtree(project.temp_dir, ignore_errors=True)


def to_dict(project: Project) -> dict:
    data = asdict(project)
    data["temp_dir"] = str(project.temp_dir)
    return data

