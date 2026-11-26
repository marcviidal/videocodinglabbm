import subprocess

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ZIGZAG_ORDER = sorted(
    ((i, j) for i in range(8) for j in range(8)),
    key=lambda p: (p[0] + p[1], p[0] if (p[0] + p[1]) % 2 else -p[0]),
)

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
    
    def resize(src, dst, factor, sws_flags=None):
        """Reduce la imagen a 1/factor con FFmpeg (p. ej. factor=2 -> 1/2).

        sws_flags: algoritmo de escalado ('bilinear', 'lanczos', 'neighbor'...).
        Si es None, FFmpeg usa el suyo por defecto (bicubic).
        """
        # -2 mantiene la proporción y fuerza un valor par, por si el formato lo exige
        scale = f"scale=iw/{factor}:ih/{factor}"
        if sws_flags:
            scale += f":flags={sws_flags}"
        subprocess.run(
            ["ffmpeg", "-y", "-i", src, "-vf", scale, dst],
            check=True, capture_output=True)

    def zigzag(block):
        """Lee una matriz 8x8 en zigzag y devuelve una lista de 64 valores."""
        block = np.asarray(block)
        return [block[i, j] for i, j in ZIGZAG_ORDER]


    def inverse_zigzag(values):
        """Reconstruye la matriz 8x8 a partir de la lista de 64 valores."""
        values = np.asarray(values)
        block = np.zeros((8, 8), dtype=values.dtype)
        for k, (i, j) in enumerate(ZIGZAG_ORDER):
            block[i, j] = values[k]
        return block
        

#Task 1: rgb_to yuv and yuv_to_rgb

# Test with a red pixel
#rgb = np.array([255, 0, 0], dtype=float)

#yuv = ColorTranslator.rgb_to_yuv(rgb)
#print("YUV:", yuv)

#rgb_recovered = ColorTranslator.yuv_to_rgb(yuv)
#print("Recovered RGB:", round(rgb_recovered[0]), round(rgb_recovered[1]), round(rgb_recovered[2]))
# croissant_444 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_444.png").convert("RGB")))
# croissant_420 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_420.png").convert("RGB")))
# croissant_422 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_422.png").convert("RGB")))
# croissant_411 = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("croissant_411.png").convert("RGB")))

# blurred_croissant_444 = gaussian_filter(croissant_444[:,:,0], sigma=1)
# blurred_croissant_420 = gaussian_filter(croissant_420[:,:,0], sigma=1)
# blurred_croissant_422 = gaussian_filter(croissant_422[:,:,0], sigma=1)
# blurred_croissant_411 = gaussian_filter(croissant_411[:,:,0], sigma=1)

# blurred_croissant_444 = np.stack([blurred_croissant_444, croissant_444[:,:,1], croissant_444[:,:,2]], axis=2)
# blurred_croissant_420 = np.stack([blurred_croissant_420, croissant_420[:,:,1], croissant_420[:,:,2]], axis=2)
# blurred_croissant_422 = np.stack([blurred_croissant_422, croissant_422[:,:,1], croissant_422[:,:,2]], axis=2)
# blurred_croissant_411 = np.stack([blurred_croissant_411, croissant_411[:,:,1], croissant_411[:,:,2]], axis=2)

# Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_444).astype(np.uint8)).save("blurred_croissant_444.png")
# Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_420).astype(np.uint8)).save("blurred_croissant_420.png")
# Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_422).astype(np.uint8)).save("blurred_croissant_422.png")
# Image.fromarray(ColorTranslator.yuv_to_rgb(blurred_croissant_411).astype(np.uint8)).save("blurred_croissant_411.png")

# task 4: reduce the image by a factor of 2, 4, and 8 using FFmpeg

# for f in [2, 4, 8]:
#     ColorTranslator.resize("src/croissant_444.png", f"ex4/croissant_1_{f}.png", f)

# # Mismo factor con otro algoritmo para comparar
# ColorTranslator.resize("src/croissant_444.png", "ex4/croissant_1_8_neighbor.png", 8, "neighbor")
# ColorTranslator.resize("src/croissant_444.png", "ex4/croissant_1_8_lanczos.png", 8, "lanczos")

# Task 5: Zigzag and inverse zigzag

m = np.arange(64).reshape(8, 8)
z = ColorTranslator.zigzag(m)
print(z[:6])  # esperado: [0, 1, 8, 16, 9, 2]
assert (ColorTranslator.inverse_zigzag(z) == m).all()
