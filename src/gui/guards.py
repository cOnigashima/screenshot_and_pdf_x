"""GUI guards for permissions and range readiness."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from utils.permissions import all_required_permissions, open_system_settings_privacy


def ensure_ready(range_set: bool) -> bool:
    perm = all_required_permissions()
    if not perm.granted:
        res = messagebox.askyesno("Permission", f"{perm.message}\n\nSystem Settings を開きますか？")
        if res:
            open_system_settings_privacy("screen")
            open_system_settings_privacy("accessibility")
        return False
    if not range_set:
        messagebox.showwarning("Range", "キャプチャ範囲を先に指定してください")
        return False
    return True
