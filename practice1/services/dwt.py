"""Transformada wavelet discreta (DWT) amb PyWavelets."""
import numpy as np
import pywt


class DWT:
    def encode(self, img):
        # https://pywavelets.readthedocs.io/en/latest/
        return pywt.dwt2(img.astype(float), "bior1.3")

    def decode(self, coeffs):
        rec = pywt.idwt2(coeffs, "bior1.3")
        # la IDWT pot donar valors fora de [0, 255]
        return np.clip(np.round(rec), 0, 255).astype(np.uint8)
