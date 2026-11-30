import numpy as np
from services.color import ColorTranslator


def test_red_pixel_to_yuv():
    y, u, v = ColorTranslator.rgb_to_yuv([255, 0, 0])
    assert round(y) == 82 and round(u) == 90 and round(v) == 240


def test_image_roundtrip():
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, (16, 16, 3)).astype(float)
    rec = ColorTranslator.yuv_to_rgb(ColorTranslator.rgb_to_yuv_image(img))
    assert np.abs(rec - img).max() < 1.5
