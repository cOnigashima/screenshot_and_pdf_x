"""Page advance actions (key press or click)."""

from __future__ import annotations

from typing import Tuple


def _pyautogui():
    import pyautogui  # type: ignore

    pyautogui.FAILSAFE = False
    return pyautogui


def send_key(key: str) -> None:
    py = _pyautogui()
    py.press(key)


def click_point(point: Tuple[int, int]) -> None:
    py = _pyautogui()
    py.click(x=point[0], y=point[1])

