import numpy as np
from services.codec import Codec8x8


def _block():
    rng = np.random.default_rng(0)
    return np.clip(np.add.outer(np.arange(8) * 8, np.arange(8) * 8) + 60
                   + rng.normal(0, 6, (8, 8)), 0, 255)


def test_dct_idct_roundtrip():
    block = _block()
    err = np.abs(Codec8x8.idct(Codec8x8.dct(block)) - np.round(block)).max()
    assert err <= 1


def test_quant_table_quality_extremes():
    assert Codec8x8.quant_table(100).max() == 1
    assert Codec8x8.quant_table(10).mean() > Codec8x8.quant_table(90).mean()


def test_lower_quality_means_more_zeros():
    block = _block()
    zeros_hi = (Codec8x8.encode(block, 90) == 0).sum()
    zeros_lo = (Codec8x8.encode(block, 10) == 0).sum()
    assert zeros_lo > zeros_hi


def test_encode_decode_error_is_small_at_high_quality():
    block = _block()
    dec = Codec8x8.decode(Codec8x8.encode(block, 90), 90)
    assert np.abs(dec - block).mean() < 3
