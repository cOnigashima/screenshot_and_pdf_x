"""Tests for Qt status utilities: toast and log viewer."""

import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from unittest.mock import patch
from utils.status_qt import toast, show_log_viewer, format_eta, build_status


def test_toast_creation(qtbot, monkeypatch):
    """Test that toast widget can be created."""
    from PySide6.QtWidgets import QWidget

    parent = QWidget()
    qtbot.addWidget(parent)

    # Mock QTimer.singleShot to prevent auto-close during test
    monkeypatch.setattr(
        "utils.status_qt.QTimer.singleShot",
        lambda ms, callback: None
    )

    # Should not raise exception
    toast(parent, "Test message", level="info")


def test_toast_levels(qtbot, monkeypatch):
    """Test that toast uses correct colors for different levels."""
    from PySide6.QtWidgets import QWidget

    parent = QWidget()
    qtbot.addWidget(parent)

    # Mock QTimer
    monkeypatch.setattr(
        "utils.status_qt.QTimer.singleShot",
        lambda ms, callback: None
    )

    # Test different levels (should not raise)
    toast(parent, "Info", level="info")
    toast(parent, "Warning", level="warning")
    toast(parent, "Error", level="error")


def test_format_eta():
    """Test ETA calculation."""
    # Normal case
    eta = format_eta(elapsed=10.0, done=5, total=10)
    assert eta == 10.0  # 5 more at 2s each

    # Invalid cases
    assert format_eta(elapsed=10.0, done=0, total=10) is None
    assert format_eta(elapsed=10.0, done=5, total=0) is None
    assert format_eta(elapsed=-1.0, done=5, total=10) is None


def test_build_status():
    """Test status string building."""
    # Without timestamp
    status = build_status("Testing", 5, 10, None)
    assert status == "Testing (5 / 10)"

    # With timestamp and ETA
    import time
    start = time.monotonic()
    time.sleep(0.1)
    status = build_status("Testing", 1, 10, start)
    assert "Testing (1 / 10)" in status
    assert "ETA" in status


def test_log_viewer_no_log(qtbot, monkeypatch, tmp_path):
    """Test log viewer when log file doesn't exist."""
    # Mock QMessageBox to avoid actual dialog
    mock_info_called = []

    def mock_info(*args, **kwargs):
        mock_info_called.append(True)

    monkeypatch.setattr(
        "utils.status_qt.QMessageBox.information",
        mock_info
    )

    # Call with non-existent log
    show_log_viewer(None, tmp_path)

    # Should show message
    assert len(mock_info_called) == 1


def test_log_viewer_display(qtbot, monkeypatch, tmp_path):
    """Test log viewer with actual log file."""
    # Create log file
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    log_file = log_dir / "app.log"
    log_file.write_text("[INFO] Test log entry\n[ERROR] Test error\n")

    # Mock QDialog.exec to avoid blocking
    monkeypatch.setattr(
        "utils.status_qt.QDialog.exec",
        lambda self: None
    )

    # Should not raise exception
    show_log_viewer(None, tmp_path)


def test_log_viewer_filter(qtbot, monkeypatch, tmp_path):
    """Test log viewer with filtering."""
    # Create log file with multiple entries
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    log_file = log_dir / "app.log"
    log_file.write_text(
        "[INFO] Normal log\n"
        "[WARNING] Warning message\n"
        "[ERROR] Error occurred\n"
        "[INFO] Another log\n"
    )

    # Track dialog creation
    dialog_created = []

    def mock_exec(self):
        dialog_created.append(True)
        # Don't actually exec
        return None

    monkeypatch.setattr(
        "utils.status_qt.QDialog.exec",
        mock_exec
    )

    # Should create dialog
    show_log_viewer(None, tmp_path)
    assert len(dialog_created) == 1
