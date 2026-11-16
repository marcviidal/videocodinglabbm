
import numpy as np

class ColorTranslator:
    def rgb_to_yuv(rgb):
        m = np.array([
            [0.299000,  0.587000,  0.114000],
            [-0.147108, -0.288804,  0.435912],
            [0.614777, -0.514799, -0.099978]
        ])

        rgb = np.asarray(rgb, dtype=float)

        # Convert RGB to YUV
        yuv = np.dot(m, rgb)

        # Shift U and V values
        yuv[..., 1:] += 0.5

        return yuv

    def yuv_to_rgb(yuv):
        m = np.array([
            [1.000,  0.000,  1.140],
            [1.000, -0.394, -0.581],
            [1.000,  2.032,  0.000]
        ])

        yuv = np.asarray(yuv, dtype=float).copy()

        # Remove U and V offset
        yuv[..., 1:] -= 0.5

        # Convert YUV to RGB
        rgb = np.dot(m, yuv)

        return rgb


# Test with a red pixel
rgb = np.array([255, 0, 0], dtype=float)

yuv = ColorTranslator.rgb_to_yuv(rgb)
print("YUV:", yuv)

rgb_recovered = ColorTranslator.yuv_to_rgb(yuv)
print("Recovered RGB:", rgb_recovered)
