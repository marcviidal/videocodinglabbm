import numpy as np
from services.dwt import DWT
from services.metrics import psnr


def test_dwt_roundtrip():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, (32, 32)).astype(np.uint8)
    d = DWT()
    rec = d.decode(d.encode(img))
    assert np.abs(rec[:32, :32].astype(int) - img.astype(int)).max() <= 1


def test_psnr_decreases_with_noise():
    a = np.full((16, 16), 100, dtype=np.uint8)
    b = a + 1
    c = a + 10
    assert psnr(a, b) > psnr(a, c)
