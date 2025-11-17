import types

import automation.page_turn as pt


def test_send_key_calls_pyautogui(monkeypatch):
    calls = []
    fake = types.SimpleNamespace(press=lambda k: calls.append(k), FAILSAFE=None)
    monkeypatch.setattr(pt, "_pyautogui", lambda: fake)
    pt.send_key("right")
    assert calls == ["right"]


def test_click_point_calls_pyautogui(monkeypatch):
    calls = []
    fake = types.SimpleNamespace(click=lambda x, y: calls.append((x, y)), FAILSAFE=None)
    monkeypatch.setattr(pt, "_pyautogui", lambda: fake)
    pt.click_point((10, 20))
    assert calls == [(10, 20)]
