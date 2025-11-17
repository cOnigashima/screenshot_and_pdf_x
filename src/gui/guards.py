"""GUI guards for permissions and range readiness."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from utils.permissions import all_required_permissions, open_system_settings_privacy, summarize_permissions


def ensure_ready(range_set: bool) -> bool:
    perm = all_required_permissions()
    if not perm.granted:
        detail = perm.detail or ""
        action = perm.next_action or "System Settings を開きますか？"
        summary = summarize_permissions()
        res = messagebox.askyesno("Permission", f"{perm.message}\n{detail}\n現在: {summary}\n\n{action}")
        if res:
            open_system_settings_privacy("screen")
            open_system_settings_privacy("accessibility")
        return False
    if not range_set:
        messagebox.showwarning("Range", "キャプチャ範囲を先に指定してください")
        return False
    return True
