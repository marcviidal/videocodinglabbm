import os
import shutil
import pytest
from PIL import Image
from services.ffmpeg_client import resize_with_ffmpeg
from services.resize import resize


@pytest.mark.skipif(
    not os.environ.get("FFMPEG_URL") and shutil.which("ffmpeg") is None,
    reason="Neither the FFmpeg service nor the local executable is available",
)
def test_resize_halves_image(tmp_path):
    src, dst = tmp_path / "a.png", tmp_path / "b.png"
    Image.new("RGB", (64, 32), (200, 10, 10)).save(src)
    if os.environ.get("FFMPEG_URL"):
        dst.write_bytes(resize_with_ffmpeg(src.read_bytes(), 2))
    else:
        resize(str(src), str(dst), 2)
    with Image.open(dst) as image:
        assert image.size == (32, 16)
