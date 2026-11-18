
import numpy as np
import cv2
from cv2 import cv

class ColorTranslator:
    def rgb_to_yuv(rgb):

        y = 0.257 * rgb[0] + 0.504 * rgb[1] + 0.098 * rgb[2] + 16
        u = -0.148 * rgb[0] - 0.291 * rgb[1] + 0.439 * rgb[2] + 128
        v = 0.439 * rgb[0] - 0.368 * rgb[1] - 0.071 * rgb[2] + 128

        # Convert RGB to YUV
        yuv = np.array([y, u, v], dtype=float)

        return yuv

    def yuv_to_rgb(yuv):
        
        print("Y =", yuv[0])
        print("U =", yuv[1])
        print("V =", yuv[2])
        b = 1.164 * (yuv[0] - 16) + 2.018 * (yuv[1] - 128)
        g = 1.164 * (yuv[0] - 16) - 0.813 * (yuv[2] - 128) - 0.391 * (yuv[1] - 128)
        r = 1.164 * (yuv[0] - 16) + 1.596 * (yuv[2] - 128)
        
        # Convert YUV to RGB
        rgb = np.array([r, g, b], dtype=float)

        return rgb


# Test with a red pixel
rgb = np.array([255, 0, 0], dtype=float)

yuv = ColorTranslator.rgb_to_yuv(rgb)
print("YUV:", yuv)

rgb_recovered = ColorTranslator.yuv_to_rgb(yuv)
print("Recovered RGB:", round(rgb_recovered[0]), round(rgb_recovered[1]), round(rgb_recovered[2]))
