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
croissant_444 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_444.png").convert("RGB")))
croissant_420 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_420.png").convert("RGB")))
croissant_422 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_422.png").convert("RGB")))
croissant_411 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_411.png").convert("RGB")))

blurred_croissant_444 = gaussian_filter(croissant_444[:,:,0], sigma=1)
blurred_croissant_420 = gaussian_filter(croissant_420[:,:,0], sigma=1)
blurred_croissant_422 = gaussian_filter(croissant_422[:,:,0], sigma=1)
blurred_croissant_411 = gaussian_filter(croissant_411[:,:,0], sigma=1)

blurred_croissant_444 = np.stack([blurred_croissant_444, croissant_444[:,:,1], croissant_444[:,:,2]], axis=2)
blurred_croissant_420 = np.stack([blurred_croissant_420, croissant_420[:,:,1], croissant_420[:,:,2]], axis=2)
blurred_croissant_422 = np.stack([blurred_croissant_422, croissant_422[:,:,1], croissant_422[:,:,2]], axis=2)
blurred_croissant_411 = np.stack([blurred_croissant_411, croissant_411[:,:,1], croissant_411[:,:,2]], axis=2)

Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_444).astype(np.uint8)).save("blurred_croissant_444.png")
Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_420).astype(np.uint8)).save("blurred_croissant_420.png")
Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_422).astype(np.uint8)).save("blurred_croissant_422.png")
Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_411).astype(np.uint8)).save("blurred_croissant_411.png")
