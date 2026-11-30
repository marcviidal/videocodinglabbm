"""Run-Length Encoding."""


def rle_encode(values):
    """Codifica una sèrie com a parells (valor, repeticions)."""
    encoded = []
    for v in values:
        if encoded and encoded[-1][0] == v:
            encoded[-1] = (v, encoded[-1][1] + 1)
        else:
            encoded.append((v, 1))
    return encoded


def rle_decode(pairs):
    """Decodifica una llista de parells (valor, repeticions) a la sèrie original."""
    decoded = []
    for v, count in pairs:
        decoded.extend([v] * count)
    return decoded
