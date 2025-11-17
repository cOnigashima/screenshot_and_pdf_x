"""PDF export using fpdf2 with optional JPEG conversion."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Iterable, Optional

from fpdf import FPDF
from PIL import Image


def _as_jpeg(src: Path, quality: int) -> Path:
    img = Image.open(src)
    fd, name = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    tmp = Path(name)
    img.convert("RGB").save(tmp, format="JPEG", quality=quality)
    return tmp


def export_pdf(images: Iterable[Path], output_pdf: Path, jpeg_quality: Optional[int] = None) -> None:
    pdf = FPDF(unit="pt")
    temp_files: list[Path] = []
    try:
        for img_path in images:
            use_path = img_path
            if jpeg_quality is not None:
                use_path = _as_jpeg(img_path, jpeg_quality)
                temp_files.append(use_path)

            with Image.open(use_path) as img:
                w, h = img.size
            pdf.add_page(format=(w, h))
            pdf.image(str(use_path), x=0, y=0, w=w, h=h)

        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        pdf.output(str(output_pdf))
    finally:
        for tmp in temp_files:
            tmp.unlink(missing_ok=True)
