"""Qt export dialog with JPEG quality option."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from PySide6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout,
    QFileDialog, QCheckBox, QSlider, QLabel, QPushButton
)
from PySide6.QtCore import Qt


def ask_export_options(parent: QWidget | None, initialdir: Optional[Path] = None) -> Tuple[Optional[Path], Optional[int]]:
    """Show save dialog + quality selector.

    Returns (pdf_path, jpeg_quality or None). jpeg_quality is set when
    "size reduction" is checked; otherwise None.
    """

    # File save dialog
    path, _ = QFileDialog.getSaveFileName(
        parent,
        "PDFとして保存",
        str(initialdir) if initialdir else "",
        "PDF Files (*.pdf)"
    )

    if not path:
        return None, None

    # Options dialog
    dialog = QDialog(parent)
    dialog.setWindowTitle("PDFオプション")
    dialog.setModal(True)

    layout = QVBoxLayout(dialog)

    # JPEG option checkbox
    use_jpeg_check = QCheckBox("省サイズモード(JPEG変換)")
    use_jpeg_check.setChecked(True)
    layout.addWidget(use_jpeg_check)

    # Quality slider
    quality_label = QLabel("JPEG品質 (50-100)")
    layout.addWidget(quality_label)

    slider_layout = QHBoxLayout()
    quality_slider = QSlider(Qt.Horizontal)
    quality_slider.setMinimum(50)
    quality_slider.setMaximum(100)
    quality_slider.setValue(90)
    slider_layout.addWidget(quality_slider)

    quality_value_label = QLabel("90")
    slider_layout.addWidget(quality_value_label)

    layout.addLayout(slider_layout)

    # Update value label when slider changes
    def update_value_label(value: int):
        quality_value_label.setText(str(value))

    quality_slider.valueChanged.connect(update_value_label)

    # OK button
    ok_button = QPushButton("OK")
    ok_button.clicked.connect(dialog.accept)
    layout.addWidget(ok_button, alignment=Qt.AlignRight)

    # Show dialog and wait for result
    result = dialog.exec()

    if result != QDialog.Accepted:
        return None, None

    # Return path and quality
    quality = quality_slider.value() if use_jpeg_check.isChecked() else None
    return Path(path), quality
