import time
from pathlib import Path

from PIL import Image

from storage.pdf_export import export_pdf


def make_images(tmp: Path, n: int = 20) -> list[Path]:
    imgs = []
    for i in range(1, n + 1):
        p = tmp / f"page_{i:04d}.png"
        img = Image.new("RGB", (800, 1200), color=(i % 255, 128, 128))
        img.save(p)
        imgs.append(p)
    return imgs


def test_pdf_export_under_15s(tmp_path: Path):
    imgs = make_images(tmp_path, n=50)
    pdf_path = tmp_path / "out.pdf"
    start = time.monotonic()
    export_pdf(imgs, pdf_path, jpeg_quality=None)
    elapsed = time.monotonic() - start
    assert pdf_path.exists()
    assert elapsed < 15.0
