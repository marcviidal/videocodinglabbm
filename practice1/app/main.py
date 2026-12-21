"""FastAPI endpoints for the image coding practice."""

import io
import json
import math
from typing import Annotated, Literal

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from services.codec import Codec8x8
from services.color import ColorTranslator
from services.ffmpeg_client import FFmpegError, battle_with_ffmpeg, resize_with_ffmpeg
from services.metrics import psnr
from services.rle import rle_encode
from services.zigzag import zigzag

app = FastAPI(title="practice1", description="Mini-JPEG image processing API")


class RGBRequest(BaseModel):
    """One RGB pixel, with each channel in the standard 8-bit range."""

    rgb: tuple[
        Annotated[int, Field(ge=0, le=255)],
        Annotated[int, Field(ge=0, le=255)],
        Annotated[int, Field(ge=0, le=255)],
    ] = Field(description="Red, green and blue values (0-255)")


def _read_image(data: bytes) -> Image.Image:
    """Open an uploaded image and return it with its orientation applied."""
    try:
        with Image.open(io.BytesIO(data)) as source:
            source.load()
            return ImageOps.exif_transpose(source).copy()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is not a valid image",
        ) from exc


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/color/rgb-to-yuv", summary="Convert one RGB pixel to YUV")
def rgb_to_yuv(request: RGBRequest):
    """Convert an 8-bit RGB pixel with the S1 BT.601 limited-range formula."""
    yuv = ColorTranslator.rgb_to_yuv(request.rgb)
    return {"yuv": [float(channel) for channel in yuv]}


@app.post("/image/resize", summary="Resize an uploaded image")
async def resize_image(
    file: UploadFile = File(..., description="Image to resize"),
    factor: float = Query(
        2.0,
        gt=0,
        le=16,
        description="Divide width and height by this factor",
    ),
):
    """Resize through the FFmpeg service. Factor 2 halves both dimensions."""
    image = _read_image(await file.read()).convert("RGB")
    output = io.BytesIO()
    image.save(output, format="PNG")
    try:
        resized = await run_in_threadpool(resize_with_ffmpeg, output.getvalue(), factor)
    except FFmpegError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return Response(
        content=resized,
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="resized.png"'},
    )


@app.post("/image/chroma", summary="Encode an image with JPEG chroma subsampling")
async def chroma_image(
    file: UploadFile = File(..., description="Image to encode"),
    subsampling: Literal["4:4:4", "4:2:2", "4:2:0"] = Form(
        ..., description="JPEG chroma sampling mode"
    ),
):
    """Return a JPEG using the requested chroma subsampling mode."""
    image = _read_image(await file.read()).convert("RGB")
    # Pillow's JPEG subsampling values: 0=4:4:4, 1=4:2:2, 2=4:2:0.
    sampling_id = {"4:4:4": 0, "4:2:2": 1, "4:2:0": 2}[subsampling]
    output = io.BytesIO()
    image.save(output, format="JPEG", quality=95, subsampling=sampling_id)
    return Response(
        content=output.getvalue(),
        media_type="image/jpeg",
        headers={"Content-Disposition": 'attachment; filename="chroma.jpg"'},
    )


@app.post("/jpeg/encode", summary="Run the S1 mini-JPEG encoder")
async def encode_jpeg(
    file: UploadFile = File(..., description="Image to encode"),
    quality: int = Query(
        50,
        ge=1,
        le=100,
        description="Mini-JPEG quality from 1 to 100",
    ),
):
    """Encode grayscale 8x8 blocks and report the RLE payload size and PSNR."""
    image = _read_image(await file.read()).convert("L")
    original = np.asarray(image, dtype=np.uint8)
    height, width = original.shape
    padded = np.pad(
        original,
        ((0, (-height) % 8), (0, (-width) % 8)),
        mode="edge",
    )
    reconstructed = np.empty_like(padded)
    rle_payload = []

    for top in range(0, padded.shape[0], 8):
        for left in range(0, padded.shape[1], 8):
            block = padded[top : top + 8, left : left + 8].astype(float)
            coefficients = Codec8x8.encode(block, quality)
            decoded = Codec8x8.decode(coefficients, quality)
            reconstructed[top : top + 8, left : left + 8] = decoded.astype(np.uint8)

            # Count the actual compact JSON representation of each RLE block.
            pairs = rle_encode(zigzag(coefficients))
            rle_payload.append([[int(value), int(count)] for value, count in pairs])

    serialized = json.dumps(rle_payload, separators=(",", ":")).encode("utf-8")
    reconstructed = reconstructed[:height, :width]
    quality_db = float(psnr(original, reconstructed))
    return {
        "size_bytes": len(serialized),
        "psnr_db": quality_db if math.isfinite(quality_db) else None,
    }


@app.post("/battle", summary="Compare JPEG and JPEG2000")
async def battle(
    file: UploadFile = File(..., description="Image to compare"),
    target_bytes: int = Form(..., ge=1, description="Target encoded size in bytes"),
):
    """Compare grayscale encodings at the nearest sizes found to the target."""
    image = _read_image(await file.read()).convert("L")
    output = io.BytesIO()
    image.save(output, format="PNG")
    try:
        return await run_in_threadpool(
            battle_with_ffmpeg, output.getvalue(), target_bytes
        )
    except FFmpegError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
