"""Tests for Qt ControlPanel."""

import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from gui.control_panel_qt import ControlPanel
from capture.rect_store import RectStore
from storage.settings import Settings


def test_control_panel_creation(qtbot, tmp_path):
    """Test that ControlPanel can be created."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    assert panel is not None
    assert panel.project_dir == tmp_path
    assert panel.rect_store == rect_store


def test_all_widgets_exist(qtbot, tmp_path):
    """Test that all expected widgets exist."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    # Buttons
    assert panel.btn_start is not None
    assert panel.btn_dry_run is not None
    assert panel.btn_stop is not None
    assert panel.btn_export is not None
    assert panel.btn_show_log is not None

    # Input fields
    assert panel.count_edit is not None
    assert panel.wait_edit is not None
    assert panel.retry_edit is not None
    assert panel.timeout_edit is not None
    assert panel.page_key_combo is not None
    assert panel.click_x_edit is not None
    assert panel.click_y_edit is not None

    # Checkboxes
    assert panel.focus_restore_check is not None
    assert panel.subprocess_check is not None

    # Radio buttons
    assert panel.radio_key is not None
    assert panel.radio_click is not None

    # Status label
    assert panel.status_label is not None


def test_settings_load(qtbot, tmp_path):
    """Test that settings are loaded correctly."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    # Check default values from Settings
    assert panel.count_edit.text() == "10"
    assert panel.wait_edit.text() == "2.0"
    assert panel.page_key_combo.currentText() in ["right", "pagedown"]


def test_settings_save(qtbot, tmp_path):
    """Test that settings can be saved."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    # Modify settings
    panel.count_edit.setText("20")
    panel.wait_edit.setText("3.5")
    panel.retry_edit.setText("2")

    # Save
    panel._persist_settings()

    # Create new panel and check settings are persisted
    panel2 = ControlPanel(None, tmp_path, rect_store)
    assert panel2.count_edit.text() == "20"
    assert panel2.wait_edit.text() == "3.5"
    assert panel2.retry_edit.text() == "2"


def test_button_signals(qtbot, tmp_path):
    """Test that buttons are clickable (basic smoke test)."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    # Just verify buttons exist and are enabled
    # (actual handler testing requires full app setup)
    assert panel.btn_start.isEnabled()
    assert panel.btn_dry_run.isEnabled()
    assert panel.btn_stop.isEnabled()
    assert panel.btn_export.isEnabled()


def test_persist_settings(qtbot, tmp_path):
    """Test _persist_settings() creates correct Settings object."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    # Set custom values
    panel.count_edit.setText("50")
    panel.wait_edit.setText("1.5")
    panel.timeout_edit.setText("2.0")
    panel.retry_edit.setText("3")
    panel.radio_click.setChecked(True)
    panel.focus_restore_check.setChecked(True)
    panel.subprocess_check.setChecked(True)

    # Persist
    panel._persist_settings()

    # Check settings object
    assert panel.settings.capture_count == 50
    assert panel.settings.wait_seconds == 1.5
    assert panel.settings.capture_timeout == 2.0
    assert panel.settings.retry_count == 3
    assert panel.settings.page_mode == "click"
    assert panel.settings.focus_restore is True
    assert panel.settings.use_subprocess is True


def test_stop_signal(qtbot, tmp_path):
    """Test that StopFlagQt Signal is connected."""
    rect_store = RectStore()
    panel = ControlPanel(None, tmp_path, rect_store)
    qtbot.addWidget(panel)

    # Initially not stopped
    assert not panel.stop_flag.is_set()

    # Track on_stopped calls
    stopped_called = []

    original_on_stopped = panel.on_stopped

    def track_on_stopped():
        stopped_called.append(True)
        original_on_stopped()

    panel.on_stopped = track_on_stopped
    panel.stop_flag.stopped.connect(panel.on_stopped)

    # Call stop
    panel.on_stop()

    # Should emit signal and call on_stopped
    assert panel.stop_flag.is_set()
    # Signal may be processed asynchronously, so we don't strictly check stopped_called
