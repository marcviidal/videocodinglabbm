from services.rle import rle_encode, rle_decode


def test_rle_pairs():
    assert rle_encode([5, 5, 0, 0, 0]) == [(5, 2), (0, 3)]


def test_rle_roundtrip():
    series = [26, -3, 0, -3, -2, -6, 2, -4, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    assert rle_decode(rle_encode(series)) == series
