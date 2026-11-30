"""Redimensionat d'imatges amb FFmpeg."""
import subprocess


def resize(src, dst, factor, sws_flags=None):
    """Redueix la imatge a 1/factor amb FFmpeg (p. ex. factor=2 -> 1/2).

    sws_flags: algoritme d'escalat ('bilinear', 'lanczos', 'neighbor'...).
    Si és None, FFmpeg fa servir bicubic per defecte.
    """
    scale = f"scale=iw/{factor}:ih/{factor}"
    if sws_flags:
        scale += f":flags={sws_flags}"
    subprocess.run(
        ["ffmpeg", "-y", "-i", src, "-vf", scale, dst],
        check=True, capture_output=True)
