import sys
import time
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PIL import Image

from storage.pdf_export import export_pdf


def make_images(tmp: Path, n: int = 50) -> list[Path]:
    imgs = []
    for i in range(1, n + 1):
        p = tmp / f"page_{i:04d}.png"
        img = Image.new("RGB", (400, 600), color=(i % 255, 128, 128))
        img.save(p)
        imgs.append(p)
    return imgs


def test_pdf_perf_under_10s(tmp_path: Path):
    imgs = make_images(tmp_path)
    pdf_path = tmp_path / "out.pdf"
    start = time.monotonic()
    export_pdf(imgs, pdf_path, jpeg_quality=None)
    elapsed = time.monotonic() - start
    assert pdf_path.exists()
    # Spec要求は50枚<60s。テストは厳しめに10sで検証。
    assert elapsed < 10.0

