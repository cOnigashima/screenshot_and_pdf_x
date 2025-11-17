from pathlib import Path

from storage.pdf_export import export_pdf
from PIL import Image


def test_export_pdf_png(tmp_path: Path):
    img_path = tmp_path / "page_0001.png"
    Image.new("RGB", (100, 150), color=(255, 0, 0)).save(img_path)
    out = tmp_path / "out.pdf"
    export_pdf([img_path], out)
    assert out.exists()
