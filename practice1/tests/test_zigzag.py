import numpy as np
from services.zigzag import zigzag, inverse_zigzag


def test_zigzag_order():
    m = np.arange(64).reshape(8, 8)
    assert zigzag(m)[:6] == [0, 1, 8, 16, 9, 2]


def test_zigzag_roundtrip():
    m = np.arange(64).reshape(8, 8)
    assert (inverse_zigzag(zigzag(m)) == m).all()
