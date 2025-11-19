import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from storage.settings import save_settings, Settings, load_settings


def test_focus_and_click_settings_persist(tmp_path: Path):
    # prepare settings with custom click coords and focus restore
    settings = Settings(
        capture_count=5,
        wait_seconds=1.2,
        page_mode="click",
        page_key="right",
        click_x=123,
        click_y=456,
        focus_restore=True,
        use_subprocess=True,
        capture_timeout=1.0,
        retry_count=1,
    )
    save_settings(tmp_path, settings)
    loaded = load_settings(tmp_path)
    assert loaded == settings
