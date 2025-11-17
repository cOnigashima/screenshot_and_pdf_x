from pathlib import Path

from storage.pdf_export import export_pdf
from PIL import Image


def test_export_pdf_png(tmp_path: Path):
    img_path = tmp_path / "page_0001.png"
    Image.new("RGB", (100, 150), color=(255, 0, 0)).save(img_path)
    out = tmp_path / "out.pdf"
    export_pdf([img_path], out)
    assert out.exists()


def test_export_pdf_jpeg_cleanup(tmp_path: Path, monkeypatch):
    # direct temp files into tmp_path to observe cleanup
    monkeypatch.setenv("TMPDIR", str(tmp_path))

    imgs = []
    for idx in range(2):
        p = tmp_path / f"page_{idx+1:04d}.png"
        Image.new("RGB", (50, 80), color=(10 * idx, 20, 30)).save(p)
        imgs.append(p)

    out = tmp_path / "out.pdf"
    export_pdf(imgs, out, jpeg_quality=80)
    assert out.exists()
    # temporary JPEGs created inside export should be removed
    assert list(tmp_path.glob("*.jpg")) == []
