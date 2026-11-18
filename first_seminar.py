
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

class ColorTranslator:
    def rgb_to_yuv_image(rgb):
        R = rgb[:, :, 0]
        G = rgb[:, :, 1]
        B = rgb[:, :, 2]

        y = 0.257 * R + 0.504 * G + 0.098 * B + 16
        u = -0.148 * R - 0.291 * G + 0.439 * B + 128
        v = 0.439 * R - 0.368 * G - 0.071 * B + 128

        # Convert RGB to YUV
        yuv = np.stack([y, u, v], axis = 2)

        return yuv

    def yuv_to_rgb(yuv):
        Y = yuv[:,:,0]
        U = yuv[:,:,1]
        V = yuv[:,:,2]

        b = 1.164 * (Y - 16) + 2.018 * (U - 128)
        g = 1.164 * (Y - 16) - 0.813 * (V - 128) - 0.391 * (U - 128)
        r = 1.164 * (Y - 16) + 1.596 * (V - 128)

        # Convert YUV to RGB
        rgb = np.stack([r, g, b], axis = 2)

        return rgb


# Test with a red pixel
#rgb = np.array([255, 0, 0], dtype=float)

#yuv = ColorTranslator.rgb_to_yuv(rgb)
#print("YUV:", yuv)

#rgb_recovered = ColorTranslator.yuv_to_rgb(yuv)
#print("Recovered RGB:", round(rgb_recovered[0]), round(rgb_recovered[1]), round(rgb_recovered[2]))
croissant_444 = Image.open("croissant_444.png").convert("RGB")
croissant_420 = Image.open("croissant_420.png").convert("RGB")
croissant_422 = Image.open("croissant_422.png").convert("RGB")
croissant_411 = Image.open("croissant_411.png").convert("RGB")
print(croissant_444)
print(croissant_420)
print(croissant_422)
print(croissant_411.size())


img = np.array(Image.open("croissant.png").convert("RGB"))

yuv = ColorTranslator.rgb_to_yuv_image(img)
