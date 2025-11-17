from utils.permissions import summarize_permissions, PermissionResult


def test_summarize_permissions_runs(monkeypatch):
    # force deterministic results
    monkeypatch.setattr("utils.permissions.check_screen_recording", lambda: PermissionResult(True, ""))
    monkeypatch.setattr("utils.permissions.check_accessibility", lambda: PermissionResult(False, ""))
    summary = summarize_permissions()
    assert "ScreenRecording" in summary and "Accessibility" in summary
    assert "NG" in summary
