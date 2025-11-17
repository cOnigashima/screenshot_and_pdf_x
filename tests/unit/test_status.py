import time

from utils.status import build_status, format_eta


def test_format_eta_basic():
    assert format_eta(elapsed=2.0, done=2, total=4) == 2.0
    assert format_eta(elapsed=-1, done=2, total=4) is None
    assert format_eta(elapsed=1, done=0, total=4) is None


def test_build_status_with_eta(monkeypatch):
    fake_now = [0.0]

    def fake_monotonic():
        return fake_now[0]

    monkeypatch.setattr(time, "monotonic", fake_monotonic)
    start = time.monotonic()
    fake_now[0] = 1.0
    text = build_status("Capturing…", done=1, total=4, start_ts=start)
    assert "1 / 4" in text
    assert "ETA ~3.0s" in text


def test_build_status_without_start():
    assert build_status("Capturing…", 2, 4, None) == "Capturing… (2 / 4)"
