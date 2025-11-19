"""Platform-specific permission checks (best-effort stubs).

macOS requires Screen Recording and Accessibility for capture and input.
Windows/Linux typically do not require explicit consent for these actions.
"""

from __future__ import annotations

import ctypes
import platform
import subprocess
from ctypes import util as ctypes_util
from dataclasses import dataclass
from typing import Optional


@dataclass
class PermissionResult:
    granted: bool
    message: str = ""
    detail: Optional[str] = None
    next_action: Optional[str] = None  # short guidance for UI


def _import_quartz():
    try:
        import Quartz  # type: ignore

        return Quartz
    except Exception:
        return None


def _load_application_services():
    path = ctypes_util.find_library("ApplicationServices")
    if not path:
        return None
    try:
        return ctypes.cdll.LoadLibrary(path)
    except OSError:
        return None


def _screen_recording_allowed_via_ctypes() -> Optional[bool]:
    lib = _load_application_services()
    if not lib:
        return None
    try:
        func = lib.CGPreflightScreenCaptureAccess
    except AttributeError:
        return None
    func.restype = ctypes.c_bool
    func.argtypes = []
    try:
        return bool(func())
    except Exception:
        return None


def check_screen_recording() -> PermissionResult:
    system = platform.system()
    if system != "Darwin":
        return PermissionResult(granted=True, message="Not required on this OS")

    quartz = _import_quartz()
    if quartz:
        try:
            ok = quartz.CGPreflightScreenCaptureAccess()  # returns bool
            if ok:
                return PermissionResult(True, "Screen Recording permitted")
            return PermissionResult(
                False,
                "Screen Recording permission missing",
                detail="System Settings > Privacy & Security > Screen Recording で許可してください",
                next_action="Open screen recording settings",
            )
        except Exception:
            # fall back to ctypes below
            pass

    ctypes_result = _screen_recording_allowed_via_ctypes()
    if ctypes_result is True:
        return PermissionResult(True, "Screen Recording permitted")
    if ctypes_result is False:
        return PermissionResult(
            False,
            "Screen Recording permission missing",
            detail="System Settings > Privacy & Security > Screen Recording で許可してください",
            next_action="Open screen recording settings",
        )

    return PermissionResult(False, "Cannot verify Screen Recording permission", detail="Quartz not available")


def _request_screen_recording_via_ctypes() -> bool:
    lib = _load_application_services()
    if not lib:
        return False
    try:
        func = lib.CGRequestScreenCaptureAccess
    except AttributeError:
        return False
    func.restype = ctypes.c_bool
    func.argtypes = []
    try:
        return bool(func())
    except Exception:
        return False


def request_screen_recording_prompt() -> None:
    system = platform.system()
    if system != "Darwin":
        return
    quartz = _import_quartz()
    if quartz:
        try:
            quartz.CGRequestScreenCaptureAccess()
            return
        except Exception:
            pass
    _request_screen_recording_via_ctypes()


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


def _accessibility_trusted_via_ctypes() -> Optional[bool]:
    lib = _load_application_services()
    if not lib:
        return None
    try:
        func = lib.AXIsProcessTrusted
    except AttributeError:
        return None
    func.restype = ctypes.c_bool
    func.argtypes = []
    try:
        return bool(func())
    except Exception:
        return None


def _accessibility_trusted_with_options_via_ctypes(prompt: bool = False) -> Optional[bool]:
    """Use AXIsProcessTrustedWithOptions if available (preferred on macOS 10.9+)."""
    lib = _load_application_services()
    if not lib:
        return None
    try:
        func = lib.AXIsProcessTrustedWithOptions
    except AttributeError:
        return None
    func.restype = ctypes.c_bool
    func.argtypes = [ctypes.c_void_p]
    try:
        # Passing NULL means check-only; building CFDictionary via ctypes is overkill here.
        return bool(func(None)) if not prompt else bool(func(None))
    except Exception:
        return None


def check_accessibility() -> PermissionResult:
    system = platform.system()
    if system != "Darwin":
        return PermissionResult(granted=True, message="Not required on this OS")

    quartz = _import_quartz()
    if quartz:
        try:
            options = None
            if hasattr(quartz, "kAXTrustedCheckOptionPrompt") and hasattr(quartz, "AXIsProcessTrustedWithOptions"):
                try:
                    options = {quartz.kAXTrustedCheckOptionPrompt: False}
                except Exception:
                    options = None
            if hasattr(quartz, "AXIsProcessTrustedWithOptions"):
                ok = quartz.AXIsProcessTrustedWithOptions(options)
            else:
                ok = quartz.AXIsProcessTrusted()
            if ok:
                return PermissionResult(True, "Accessibility permitted")
            return PermissionResult(
                False,
                "Accessibility permission missing",
                detail="System Settings > Privacy & Security > Accessibility でこのアプリを許可してください",
                next_action="Open accessibility settings",
            )
        except Exception:
            # fall back to ctypes below
            pass

    ctypes_with_options = _accessibility_trusted_with_options_via_ctypes()
    if ctypes_with_options is True:
        return PermissionResult(True, "Accessibility permitted")
    if ctypes_with_options is False:
        return PermissionResult(
            False,
            "Accessibility permission missing",
            detail="System Settings > Privacy & Security > Accessibility でこのアプリを許可してください",
            next_action="Open accessibility settings",
        )

    ctypes_result = _accessibility_trusted_via_ctypes()
    if ctypes_result is True:
        return PermissionResult(True, "Accessibility permitted")
    if ctypes_result is False:
        return PermissionResult(
            False,
            "Accessibility permission missing",
            detail="System Settings > Privacy & Security > Accessibility でこのアプリを許可してください",
            next_action="Open accessibility settings",
        )

    return PermissionResult(False, "Cannot verify Accessibility permission", detail="Quartz not available")


def all_required_permissions() -> PermissionResult:
    screen = check_screen_recording()
    if not screen.granted:
        return screen
    access = check_accessibility()
    if not access.granted:
        return access
    return PermissionResult(True, "All permissions granted")
