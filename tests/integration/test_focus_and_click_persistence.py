"""E2E-ish smoke to ensure click/focus settings persist across save/load."""

import json
from pathlib import Path

from storage.settings import Settings, save_settings, load_settings


def test_click_focus_persistence_roundtrip(tmp_path: Path) -> None:
    # arrange specific settings
    settings = Settings(
        capture_count=5,
        wait_seconds=1.2,
        page_mode="click",
        page_key="pagedown",
        click_x=321,
        click_y=654,
        focus_restore=True,
        use_subprocess=True,
        capture_timeout=2.5,
    )
    save_settings(tmp_path, settings)

    # simulate later load (e.g., GUI init)
    loaded = load_settings(tmp_path)

    assert loaded == settings

    # also ensure persisted JSON contains the fields for future UI
    data = json.loads((tmp_path / "settings.json").read_text())
    assert data["click_x"] == 321
    assert data["click_y"] == 654
    assert data["focus_restore"] is True
    assert data["use_subprocess"] is True
    assert data["capture_timeout"] == 2.5
