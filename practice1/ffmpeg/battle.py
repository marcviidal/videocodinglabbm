"""Compare JPEG and JPEG2000 at a similar file size using FFmpeg."""

import math
import re
import struct
import subprocess
import tempfile
from pathlib import Path


def _ffmpeg(*args):
    return subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-y", *map(str, args)],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )


def _metrics(encoded, original):
    result = _ffmpeg(
        "-i", encoded, "-i", original,
        "-filter_complex",
        "[0:v]format=gray,split=2[a][b];"
        "[1:v]format=gray,split=2[c][d];"
        "[a][c]psnr[p];[b][d]ssim[s]",
        "-map", "[p]", "-map", "[s]", "-f", "null", "-",
    )
    psnr_match = re.search(r"average:([^\s]+)", result.stderr)
    ssim_match = re.search(r"All:([^\s]+)", result.stderr)
    if not psnr_match or not ssim_match:
        raise ValueError("FFmpeg did not report both metrics")
    psnr = float(psnr_match.group(1))
    return {"psnr_db": psnr if math.isfinite(psnr) else None,
            "ssim": float(ssim_match.group(1))}


def _search(original, output, target, encode_args, low, high, iterations):
    """Keep the encoding whose size is closest to the requested size."""
    best = None
    best_distance = float("inf")
    is_jpeg = output.suffix == ".jpg"

    def encode(setting):
        nonlocal best, best_distance
        _ffmpeg("-i", original, "-frames:v", "1", *encode_args(setting), output)
        data = output.read_bytes()
        distance = abs(len(data) - target)
        if distance < best_distance:
            best, best_distance = data, distance
        return len(data)

    encode(low)
    encode(high)
    for _ in range(iterations):
        setting = (low + high) / 2
        if is_jpeg:
            setting = round(setting)
        size = encode(setting)
        if size == target:
            break
        # Higher JPEG quantizers and JPEG2000 rates produce smaller files.
        if size > target:
            low = setting + (1 if is_jpeg else 0)
        else:
            high = setting - (1 if is_jpeg else 0)
        if low > high:
            break
    output.write_bytes(best)


def compare(image, target):
    """Return actual sizes and metrics for two encodings of a grayscale PNG."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        original = root / "original.png"
        jpeg = root / "image.jpg"
        jpeg2000 = root / "image.jp2"
        original.write_bytes(image)

        _search(
            original, jpeg, target,
            lambda q: ["-c:v", "mjpeg", "-pix_fmt", "yuvj444p",
                       "-qmax", "100", "-q:v", str(q)],
            2, 100, 8,
        )
        # Start with the same raw-size estimate used in S1, then refine it.
        width, height = struct.unpack(">II", image[16:24])
        pixels = width * height
        rate_limit = max(2.0, 4 * pixels / max(target, 1))
        _search(
            original, jpeg2000, target,
            lambda rate: ["-c:v", "jpeg2000", "-pix_fmt", "gray", "-pred", "1",
                          "-layer_rates", f"{rate:.4f}"],
            1.0, rate_limit, 9,
        )

        result = {"target_bytes": target}
        for name, path in (("jpeg", jpeg), ("jpeg2000", jpeg2000)):
            result[name] = {"size_bytes": path.stat().st_size, **_metrics(path, original)}
        return result
