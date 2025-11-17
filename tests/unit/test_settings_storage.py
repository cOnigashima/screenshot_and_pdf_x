from pathlib import Path

from storage.settings import Settings, load_settings, save_settings


def test_settings_roundtrip(tmp_path: Path):
    s = Settings(capture_count=12, wait_seconds=1.5, page_mode="click", click_x=100, click_y=200, focus_restore=True, use_subprocess=False, capture_timeout=3.0)
    save_settings(tmp_path, s)
    loaded = load_settings(tmp_path)
    assert loaded == s

