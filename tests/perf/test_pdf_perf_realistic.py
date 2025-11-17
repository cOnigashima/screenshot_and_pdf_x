import time
from pathlib import Path

from PIL import Image

from storage.pdf_export import export_pdf


def test_pdf_perf_100_pages(tmp_path: Path):
    # generate 100 modest-size pages
    imgs = []
    for i in range(100):
        p = tmp_path / f"page_{i+1:04d}.png"
        Image.new("RGB", (600, 900), color=(i % 255, 128, 200)).save(p)
        imgs.append(p)

    out = tmp_path / "out.pdf"
    start = time.monotonic()
    export_pdf(imgs, out, jpeg_quality=85)
    elapsed = time.monotonic() - start
    assert out.exists()
    # Performance guardrail: 100pp with JPEG should finish < 25s on dev-class machines
    assert elapsed < 25.0
