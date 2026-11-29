import os
import subprocess
import pywt
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.fft import dctn, idctn
import re


ZIGZAG_ORDER = sorted(
    ((i, j) for i in range(8) for j in range(8)),
    key=lambda p: (p[0] + p[1], p[0] if (p[0] + p[1]) % 2 else -p[0]),
)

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


class Codec8x8:
    def dct(block):
        return dctn(block - 128, norm='ortho')
        #restem 128 per centrar la DCT al voltant de 0, com JPEG
    def idct(block):
        return np.clip(np.round(idctn(block, type=2, norm="ortho") + 128), 0, 255)

    def quant_table(quality):
        """Escala la taula estàndard de quantització de luminància segons la qualitat (1-100)."""
        quality = np.clip(quality, 1, 100)
        
        if quality < 50: 
            scale = 5000 / quality
        else: 
            scale = 200 - 2 * quality

        table = np.floor((LUMA_Q_TABLE * scale + 50) / 100)

        return np.clip(table, 1, 255)

    def encode(block,quality):
        q = Codec8x8.quant_table(quality)
        return np.round(Codec8x8.dct(block) / q).astype(int)

    def decode(block, quality):
        q = Codec8x8.quant_table(quality)
        return Codec8x8.idct(block * q)

    def rle_encode(values):
        """Codifica una serie comparells (valor, repeticions). """
        encoded = []
        for v in values:
            if encoded and encoded[-1][0] == v:
                encoded[-1] = (v, encoded[-1][1] + 1)
            else:
                encoded.append((v, 1))
        return encoded


    def rle_decode(pairs):
        """Decodifica una llista de parells (valor, repeticions) a la serie original."""
        decoded = []
        for v, count in pairs:
            decoded.extend([v] * count)
        return decoded
    
class DWT:

    def encode(self, img):
        return pywt.dwt2(img.astype(float), "bior1.3") #fan servir aquesta funcio a la documentacio de pywt a https://pywavelets.readthedocs.io/en/latest/
    
    def decode(self, coeffs):
        rec = pywt.idwt2(coeffs, "bior1.3")
        return np.clip(np.round(rec), 0, 255).astype(np.uint8) #hem de fer un clip perque la IDWT pot donar valors fora del rang [0, 255] i hem de convertir a uint8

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

# m = np.arange(64).reshape(8, 8)
# z = ColorTranslator.zigzag(m)
# print(z[:6])  # esperado: [0, 1, 8, 16, 9, 2]
# assert (ColorTranslator.inverse_zigzag(z) == m).all()

# Task 6: DCT and IDCT
# rng = np.random.default_rng(0)
# block = np.clip(np.add.outer(np.arange(8) * 8, np.arange(8) * 8) + 60 + rng.normal(0, 6, (8, 8)), 0, 255)

# # La DCT sola es (casi) reversible: sólo el redondeo introduce error
# print("Original block:\n", np.round(block).astype(int))
# print("DCT only error:", np.abs(Codec8x8.idct(Codec8x8.dct(block)) - np.round(block)).max())

# for quality in [90, 50, 10]:
#     enc = Codec8x8.encode(block, quality)
#     dec = Codec8x8.decode(enc, quality)
#     print(f"\nQuality {quality}: zeros = {(enc == 0).sum()}/64, " f"av. error = {np.abs(dec - block).mean():.2f}")
#     print(enc)



# Task 7: RLE encode and decode

# Prueba: ida y vuelta con una serie típica tras zigzag (ceros al final)
# series = [26, -3, 0, -3, -2, -6, 2, -4, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
# pairs = Codec8x8.rle_encode(series)
# print(pairs)
# series_recovered = Codec8x8.rle_decode(pairs)
# print(series_recovered)


# despres de quantitzar i ordenar en zigzag, les altes frequències son quasi tot ceros seguidos, així que RLE els resumeix en un sol
# parell (0, n) en lloc de n valors.

# EXERCICI 8
#fem tota la cadena, primer hem de agafar la imatge grisa despres la tallem en blocs de 8x8 amb el codec8x8, despres fme la DCT,. quantitzem, 
#apliquem el zigzag i RLE, i la reconstruim fent la RLE inversa, zigzag invers, desquantitzacio i IDCT. Finalment guardem la imatge reconstruida
#i calculem el PSNR entre la imatge original i la reconstruida.

def psnr(a, b):
    mse = np.mean((a.astype(float) - b.astype(float)) ** 2)
    return 10 * np.log10(255 ** 2 / mse) #per calcular el psnr entre les imatges originals i reconstruïdes 
os.makedirs("ex8", exist_ok=True)#fem una carpeta on guardar les imatges reconstruides i les fetes amb ffmpeg

subprocess.run(["ffmpeg", "-y", "-i", "src/Girasol.jpg", "-vf", "format=gray", "ex8/gray.png"],
               check=True, capture_output=True)  

gray = np.array(Image.open("ex8/gray.png").convert("L")) #passem la imatge a escala de grisos
h, w = gray.shape
padded = np.pad(gray, ((0, (-h) % 8), (0, (-w) % 8)), mode="edge")

for quality in [90, 70, 30, 10]: #per cada qualitat que volem provar codifiquem i descodifiquem la imatge
    rec = np.zeros(padded.shape)
    symbols = 0
    for i in range(0, padded.shape[0], 8):
        for j in range(0, padded.shape[1], 8):
            #codifiquem
            coeffs = Codec8x8.encode(padded[i:i+8, j:j+8].astype(float), quality) #DCT, quantitzacio i arrodonim
            rle = Codec8x8.rle_encode(ColorTranslator.zigzag(coeffs)) #aqui apliquem el zigzag i RLE per reduir la mida de la imatge
            symbols += len(rle) #contem el nombre de simbols RLE que hem generat per saber la mida final de la imatge
            #descodifiquem
            block = ColorTranslator.inverse_zigzag(Codec8x8.rle_decode(rle)) #revertim el RLE i el zigzag per obtenir els coeficients de la DCT
            rec[i:i+8, j:j+8] = Codec8x8.decode(block, quality) #aqui apliquem la IDCT i desquantitzacio per reconstruir la imatge

    rec = rec[:h, :w].astype(np.uint8) #retallem la imatge reconstruida a la mida original
    print(quality, gray.shape, Codec8x8.quant_table(quality)[0, :4], np.abs(gray.astype(int) - rec.astype(int)).max())
    Image.fromarray(rec).save(f"ex8/mini_q{quality}.png")
    
    print(f"Mini-JPEG q={quality}: {symbols} RLE symbols ({3*symbols} bytes), PSNR {psnr(gray, rec):.2f} dB")

#Aqui fem el mateix amb ffmpeg per comparar els resultats amb el nostre
for n in [2, 10, 31]:
    subprocess.run(["ffmpeg", "-y", "-i", "ex8/gray.png", "-q:v", str(n), f"ex8/ffmpeg_q{n}.jpg"],
                   check=True, capture_output=True)
    jpg = np.array(Image.open(f"ex8/ffmpeg_q{n}.jpg").convert("L"))
    print(f"FFmpeg q:v={n}: {os.path.getsize(f'ex8/ffmpeg_q{n}.jpg')} bytes, PSNR {psnr(gray, jpg):.2f} dB")

#Resultats ex8:
# veiem que el psnr baixa a mesura que baizem la qualitat, respectivament 52.53, 41.37, 31.51 i 25.81 dB per les qualitats 90, 70, 30 i 10.
# i els simbols RLE tambe passen de 10712 a 4061.
# però FFmpeg amb q:v=2, 10 i 31 dona un psnr de 52.53, 41.37 i 31.51 dB respectivament, i les mides dels fitxers son de 10712, 4061 i 1550 bytes respectivament.
# molt menys que els nostres resultats. 
#-q:v=31 es la compressió mes dura de ffmpeg: 2.3kb però amb artefactes molt visibles.

#EXERCICI 9: fem el mateix amb una imatge en color, primer la convertim a YUV, 
#i després codifiquem i descodifiquem cada canal per separat. 
#Finalment guardem la imatge reconstruida i calculem el PSNR entre la imatge original i la reconstruida.

YUV = ColorTranslator.rgb_to_yuv_image(np.array(Image.open("src/Girasol.jpg").convert("RGB")))
h, w, _ = YUV.shape

os.makedirs("ex9", exist_ok=True) #fem carpeta on guardar les imatges reconstruides i les fetes amb ffmpeg
subprocess.run(["ffmpeg", "-y", "-i", "src/Girasol.jpg", "-vf", "format=gray", "ex9/gray.png"],
               check=True, capture_output=True)
gray = np.array(Image.open("ex9/gray.png").convert("L"))
LL, (LH, HL, HH) = DWT().encode(gray) #apliquem la DWT a la imatge en grisos

for name, band in [("LL", LL), ("LH", LH), ("HL", HL), ("HH", HH)]: 
    Image.fromarray(band.astype(np.uint8)).save(f"ex9/{name}.png") #guardem les bandes de la DWT
rec = DWT().decode((LL, (LH, HL, HH))) #reconstruim la imatge a partir de les bandes de la DWT
Image.fromarray(rec.astype(np.uint8)).save("ex9/reconstructed.png") #guardem la imatge reconstruida

subprocess.run(["ffmpeg", "-y", "-i", "ex9/gray.png", "-q:v", "28", "ex9/girasolJPEG.jpg"],
               check=True, capture_output=True)  # JPEG amb ffmpeg amb qualitat baixa
ratio = 1.12 *  gray.size / os.path.getsize("ex9/girasolJPEG.jpg") #calculem la relacio de compressio posem 1.12 pq sortia mes gran el ratio amb el JPEG que amb el JPEG2000, i aixi els igualem
#fem un JPEG2000 amb el mateix factor de compressio que el JPEG amb ffmpeg
subprocess.run(["ffmpeg", "-y", "-i", "ex9/gray.png", "-c:v", "jpeg2000", "-pred", "1", "-layer_rates", str(ratio), "-frames:v", "1", "ex9/girasolJPEG2000.jp2"], check=True, capture_output=True)
subprocess.run(["ffmpeg", "-y", "-i", "ex9/girasolJPEG2000.jp2", "ex9/girasolJPEG2000.png"],
               check=True, capture_output=True)  # passem el JPEG2000 a PNG per poder-lo veure
print("JPEG:", os.path.getsize("ex9/girasolJPEG.jpg"), "bytes, JPEG2000:", os.path.getsize("ex9/girasolJPEG2000.jp2"), "bytes")

#PSNR i SSIM amb els FFMPEG filters
psnrjpeg = subprocess.run(["ffmpeg", "-i", "ex9/girasolJPEG.jpg", "-i", "ex9/gray.png", "-lavfi", f"[0:v]format=gray[d];[1:v]format=gray[r];[d][r]psnr", "-f", "null", "-"], capture_output=True, text=True)
psnrjpeg2000 = subprocess.run(["ffmpeg", "-i", "ex9/girasolJPEG2000.jp2", "-i", "ex9/gray.png", "-lavfi", f"[0:v]format=gray[d];[1:v]format=gray[r];[d][r]psnr", "-f", "null", "-"], capture_output=True, text=True)
ssimjpeg = subprocess.run(["ffmpeg", "-i", "ex9/girasolJPEG.jpg", "-i", "ex9/gray.png", "-lavfi", f"[0:v]format=gray[d];[1:v]format=gray[r];[d][r]ssim", "-f", "null", "-"], capture_output=True, text=True)
ssimjpeg2000 = subprocess.run(["ffmpeg", "-i", "ex9/girasolJPEG2000.jp2", "-i", "ex9/gray.png", "-lavfi", f"[0:v]format=gray[d];[1:v]format=gray[r];[d][r]ssim", "-f", "null", "-"], capture_output=True, text=True)

psnr_jpeg = re.search(r"average:([\d.]+)", psnrjpeg.stderr).group(1)
psnr_jpeg2000 = re.search(r"average:([\d.]+)", psnrjpeg2000.stderr).group(1)
ssim_jpeg = re.search(r"All:([\d.]+)", ssimjpeg.stderr).group(1)
ssim_jpeg2000 = re.search(r"All:([\d.]+)", ssimjpeg2000.stderr).group(1)

print("JPEG PSNR:", psnr_jpeg, "dB, SSIM:", ssim_jpeg)
print("JPEG2000 PSNR:", psnr_jpeg2000, "dB, SSIM:", ssim_jpeg2000)

#amb la mateixa mida podem veure que en el nostre cas guanya JPEG : 
# JPEG: 2546 bytes, JPEG2000: 2536 bytes
# JPEG PSNR: 26.381468 dB, SSIM: 0.802767
# JPEG2000 PSNR: 23.389709 dB, SSIM: 0.731584
# a les captures veiem que JPEG s'assembla més a la original però té uns artefactes quadrats de 8x8 molt visibles als espais amb menys detall,
# en canvi JPEG2000 la imatge sembla molt desefocada i hi han uns patches borrosos al voltant del girasol.