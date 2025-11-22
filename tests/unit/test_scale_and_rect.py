import sys

import pytest

from capture.rect_store import RectStore
from utils.scale import (
    ScaleInfo,
    detect_scale,
    logical_point_to_physical,
    logical_rect_to_physical,
    physical_point_to_logical,
)


def test_detect_scale_uses_pyautogui(monkeypatch) -> None:
    class DummyPyAuto:
        @staticmethod
        def size():
            return (2000, 1000)

    monkeypatch.setitem(sys.modules, "pyautogui", DummyPyAuto())
    scale = detect_scale((1000, 500))
    assert scale.logical_to_physical == pytest.approx(2.0)
    assert scale.physical_to_logical == pytest.approx(0.5)


def test_logical_and_physical_conversion_round_trip() -> None:
    scale = ScaleInfo(logical_to_physical=1.5, physical_to_logical=1 / 1.5)
    rect = (10, 20, 30, 40)
    phys = logical_rect_to_physical(rect, scale)
    assert phys == (15, 30, 45, 60)

    point = (12, 34)
    phys_point = logical_point_to_physical(point, scale)
    back = physical_point_to_logical(phys_point, scale)
    assert back == (12, 34)


def test_rect_store_converts_and_raises_on_missing() -> None:
    scale = ScaleInfo(logical_to_physical=2.0, physical_to_logical=0.5)
    rs = RectStore()
    rs.set_logical((1, 2, 3, 4), scale)
    assert rs.get_physical() == (2, 4, 6, 8)
    assert rs.get_logical() == (1, 2, 3, 4)

    empty = RectStore()
    with pytest.raises(ValueError):
        empty.get_logical()


def test_rect_store_uses_screen_native_geometry() -> None:
    scale = ScaleInfo(logical_to_physical=1.0, physical_to_logical=1.0)
    rs = RectStore()

    rect = (1500, 50, 200, 100)
    screen_logical = (1440, 0, 1920, 1080)
    screen_native = (2880, 0, 1920, 1080)

    rs.set_logical(
        rect,
        scale,
        screen_logical_geometry=screen_logical,
        screen_native_geometry=screen_native,
        screen_name="External",
    )

    # Expect offsets calculated relative to the selected screen's native geometry
    phys = rs.get_physical()
    assert phys == (2880 + (1500 - 1440), 0 + 50, 200, 100)
