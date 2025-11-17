"""GUI guards for permissions and range readiness."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from utils.permissions import all_required_permissions


def ensure_ready(range_set: bool) -> bool:
    perm = all_required_permissions()
    if not perm.granted:
        messagebox.showerror("Permission", perm.message)
        return False
    if not range_set:
        messagebox.showwarning("Range", "キャプチャ範囲を先に指定してください")
        return False
    return True

