from utils import permissions


def _force_darwin(monkeypatch):
    monkeypatch.setattr("platform.system", lambda: "Darwin")


def test_accessibility_ctypes_ok(monkeypatch):
    _force_darwin(monkeypatch)
    monkeypatch.setattr(permissions, "_import_quartz", lambda: None)
    monkeypatch.setattr(permissions, "_accessibility_trusted_with_options_via_ctypes", lambda: None)
    monkeypatch.setattr(permissions, "_accessibility_trusted_via_ctypes", lambda: True)

    res = permissions.check_accessibility()

    assert res.granted is True
    assert "Accessibility permitted" in res.message


def test_accessibility_ctypes_denied(monkeypatch):
    _force_darwin(monkeypatch)
    monkeypatch.setattr(permissions, "_import_quartz", lambda: None)
    monkeypatch.setattr(permissions, "_accessibility_trusted_with_options_via_ctypes", lambda: None)
    monkeypatch.setattr(permissions, "_accessibility_trusted_via_ctypes", lambda: False)

    res = permissions.check_accessibility()

    assert res.granted is False
    assert "missing" in res.message


def test_screen_recording_ctypes_paths(monkeypatch):
    _force_darwin(monkeypatch)
    monkeypatch.setattr(permissions, "_import_quartz", lambda: None)

    # denied path
    monkeypatch.setattr(permissions, "_screen_recording_allowed_via_ctypes", lambda: False)
    denied = permissions.check_screen_recording()
    assert denied.granted is False

    # allowed path
    monkeypatch.setattr(permissions, "_screen_recording_allowed_via_ctypes", lambda: True)
    allowed = permissions.check_screen_recording()
    assert allowed.granted is True


def test_accessibility_prefers_with_options(monkeypatch):
    _force_darwin(monkeypatch)

    # force Quartz unavailable
    monkeypatch.setattr(permissions, "_import_quartz", lambda: None)

    # force WithOptions success and ensure legacy path is not used
    monkeypatch.setattr(permissions, "_accessibility_trusted_with_options_via_ctypes", lambda: True)

    def fail():  # pragma: no cover - only used if wrongly called
        raise AssertionError("legacy AXIsProcessTrusted should not run when WithOptions returns True")

    monkeypatch.setattr(permissions, "_accessibility_trusted_via_ctypes", fail)

    res = permissions.check_accessibility()

    assert res.granted is True
