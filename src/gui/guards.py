"""Qt guards for permissions and range readiness."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget, QMessageBox

from utils.permissions import all_required_permissions, open_system_settings_privacy, summarize_permissions


def ensure_ready(parent: QWidget | None, range_set: bool) -> bool:
    """Check permissions and range selection.

    Args:
        parent: Parent widget for dialogs
        range_set: Whether capture range has been set

    Returns:
        True if ready to proceed, False otherwise
    """
    perm = all_required_permissions()
    if not perm.granted:
        detail = perm.detail or ""
        action = perm.next_action or "System Settings を開きますか？"
        summary = summarize_permissions()

        message = f"{perm.message}\n{detail}\n現在: {summary}\n\n{action}"

        reply = QMessageBox.question(
            parent,
            "Permission",
            message,
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            open_system_settings_privacy("screen")
            open_system_settings_privacy("accessibility")

        return False

    if not range_set:
        QMessageBox.warning(
            parent,
            "Range",
            "キャプチャ範囲を先に指定してください"
        )
        return False

    return True
