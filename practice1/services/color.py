"""Conversió de color RGB <-> YUV (BT.601, rang limitat)."""
import numpy as np


class ColorTranslator:
    @staticmethod
    def rgb_to_yuv(rgb):
        """Converteix un únic pixel [R, G, B] a [Y, U, V]."""
        R, G, B = (float(c) for c in rgb)
        y = 0.257 * R + 0.504 * G + 0.098 * B + 16
        u = -0.148 * R - 0.291 * G + 0.439 * B + 128
        v = 0.439 * R - 0.368 * G - 0.071 * B + 128
        return np.array([y, u, v])

    @staticmethod
    def rgb_to_yuv_image(rgb):
        """Converteix una imatge (H, W, 3) RGB a YUV."""
        R = rgb[:, :, 0]
        G = rgb[:, :, 1]
        B = rgb[:, :, 2]

        y = 0.257 * R + 0.504 * G + 0.098 * B + 16
        u = -0.148 * R - 0.291 * G + 0.439 * B + 128
        v = 0.439 * R - 0.368 * G - 0.071 * B + 128

        return np.stack([y, u, v], axis=2)

    @staticmethod
    def yuv_to_rgb(yuv):
        """Converteix una imatge (H, W, 3) YUV a RGB."""
        Y = yuv[:, :, 0]
        U = yuv[:, :, 1]
        V = yuv[:, :, 2]

        b = 1.164 * (Y - 16) + 2.018 * (U - 128)
        g = 1.164 * (Y - 16) - 0.813 * (V - 128) - 0.391 * (U - 128)
        r = 1.164 * (Y - 16) + 1.596 * (V - 128)

        return np.stack([r, g, b], axis=2)
