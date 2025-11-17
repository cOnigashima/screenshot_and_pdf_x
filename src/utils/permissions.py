"""Platform-specific permission checks (best-effort stubs).

macOS requires Screen Recording and Accessibility for capture and input.
Windows/Linux typically do not require explicit consent for these actions.
"""

from __future__ import annotations

import platform
import subprocess
from dataclasses import dataclass
from typing import Optional


@dataclass
class PermissionResult:
    granted: bool
    message: str = ""
    detail: Optional[str] = None
    next_action: Optional[str] = None  # short guidance for UI


def check_screen_recording() -> PermissionResult:
    system = platform.system()
    if system != "Darwin":
        return PermissionResult(granted=True, message="Not required on this OS")
    # macOS best-effort: real check would use CGPreflightScreenCaptureAccess
    try:
        import Quartz  # type: ignore

        ok = Quartz.CGPreflightScreenCaptureAccess()  # returns bool
        if ok:
            return PermissionResult(True, "Screen Recording permitted")
        return PermissionResult(
            False,
            "Screen Recording permission missing",
            detail="System Settings > Privacy & Security > Screen Recording で許可してください",
            next_action="Open screen recording settings",
        )
    except Exception:
        return PermissionResult(False, "Cannot verify Screen Recording permission", detail="Quartz not available")


def request_screen_recording_prompt() -> None:
    system = platform.system()
    if system != "Darwin":
        return
    try:
        import Quartz  # type: ignore

        Quartz.CGRequestScreenCaptureAccess()
    except Exception:
        pass


def open_system_settings_privacy(kind: str) -> None:
    """Best-effort: open macOS System Settings to the given privacy pane."""
    if platform.system() != "Darwin":
        return
    uris = {
        "screen": "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture",
        "accessibility": "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
    }
    uri = uris.get(kind)
    if not uri:
        return
    try:
        subprocess.run(["open", uri], check=False)
    except Exception:
        pass


def summarize_permissions() -> str:
    screen = check_screen_recording()
    access = check_accessibility()
    parts = []
    parts.append(f"ScreenRecording: {'OK' if screen.granted else 'NG'}")
    parts.append(f"Accessibility: {'OK' if access.granted else 'NG'}")
    return ", ".join(parts)


def check_accessibility() -> PermissionResult:
    system = platform.system()
    if system != "Darwin":
        return PermissionResult(granted=True, message="Not required on this OS")
    try:
        import Quartz  # type: ignore

        ok = Quartz.AXIsProcessTrusted()
        if ok:
            return PermissionResult(True, "Accessibility permitted")
        return PermissionResult(
            False,
            "Accessibility permission missing",
            detail="System Settings > Privacy & Security > Accessibility でこのアプリを許可してください",
            next_action="Open accessibility settings",
        )
    except Exception:
        return PermissionResult(False, "Cannot verify Accessibility permission", detail="Quartz not available")


def all_required_permissions() -> PermissionResult:
    screen = check_screen_recording()
    if not screen.granted:
        return screen
    access = check_accessibility()
    if not access.granted:
        return access
    return PermissionResult(True, "All permissions granted")
