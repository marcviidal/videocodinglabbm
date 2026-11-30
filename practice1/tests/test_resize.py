import shutil
import pytest
from PIL import Image
from services.resize import resize


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_resize_halves_image(tmp_path):
    src, dst = tmp_path / "a.png", tmp_path / "b.png"
    Image.new("RGB", (64, 32), (200, 10, 10)).save(src)
    resize(str(src), str(dst), 2)
    assert Image.open(dst).size == (32, 16)
