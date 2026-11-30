"""Lectura en zigzag d'un bloc 8x8 (com JPEG)."""
import numpy as np

ZIGZAG_ORDER = sorted(
    ((i, j) for i in range(8) for j in range(8)),
    key=lambda p: (p[0] + p[1], p[0] if (p[0] + p[1]) % 2 else -p[0]),
)


def zigzag(block):
    """Llegeix una matriu 8x8 en zigzag i retorna una llista de 64 valors."""
    block = np.asarray(block)
    return [block[i, j] for i, j in ZIGZAG_ORDER]


def inverse_zigzag(values):
    """Reconstrueix la matriu 8x8 a partir de la llista de 64 valors."""
    values = np.asarray(values)
    block = np.zeros((8, 8), dtype=values.dtype)
    for k, (i, j) in enumerate(ZIGZAG_ORDER):
        block[i, j] = values[k]
    return block
