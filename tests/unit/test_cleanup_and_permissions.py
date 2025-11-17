from pathlib import Path

from storage.cleanup import cleanup_temp_dir
from utils.permissions import PermissionResult, all_required_permissions, open_system_settings_privacy


def test_cleanup_temp_dir_keeps_files(tmp_path: Path):
    keep = tmp_path / "keep.txt"
    keep.write_text("x")
    trash = tmp_path / "trash.txt"
    trash.write_text("y")
    cleanup_temp_dir(tmp_path, keep=[keep])
    assert keep.exists()
    assert not trash.exists()


def test_permissions_structures():
    res = all_required_permissions()
    assert isinstance(res, PermissionResult)
    # function call should not raise even on non-mac
    open_system_settings_privacy("screen")

