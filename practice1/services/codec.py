"""Codec mini-JPEG per blocs 8x8: DCT + quantització."""
import numpy as np
from scipy.fft import dctn, idctn

LUMA_Q_TABLE = np.array([
    [16, 11, 10, 16,  24,  40,  51,  61],
    [12, 12, 14, 19,  26,  58,  60,  55],
    [14, 13, 16, 24,  40,  57,  69,  56],
    [14, 17, 22, 29,  51,  87,  80,  62],
    [18, 22, 37, 56,  68, 109, 103,  77],
    [24, 35, 55, 64,  81, 104, 113,  92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103,  99],
])


class Codec8x8:
    @staticmethod
    def dct(block):
        # restem 128 per centrar la DCT al voltant de 0, com JPEG
        return dctn(block - 128, norm="ortho")

    @staticmethod
    def idct(block):
        return np.clip(np.round(idctn(block, type=2, norm="ortho") + 128), 0, 255)

    @staticmethod
    def quant_table(quality):
        """Escala la taula estàndard de luminància segons la qualitat (1-100)."""
        quality = np.clip(quality, 1, 100)
        if quality < 50:
            scale = 5000 / quality
        else:
            scale = 200 - 2 * quality
        table = np.floor((LUMA_Q_TABLE * scale + 50) / 100)
        return np.clip(table, 1, 255)

    @staticmethod
    def encode(block, quality):
        q = Codec8x8.quant_table(quality)
        return np.round(Codec8x8.dct(block) / q).astype(int)

    @staticmethod
    def decode(block, quality):
        q = Codec8x8.quant_table(quality)
        return Codec8x8.idct(block * q)
