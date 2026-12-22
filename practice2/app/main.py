"""FastAPI application for P2 video codec conversions."""

from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from services.ffmpeg_client import (
    FFmpegError,
    convert_with_ffmpeg,
    create_hls_ladder_with_ffmpeg,
    create_ladder_with_ffmpeg,
)

Codec = Literal["vp8", "vp9", "h265", "av1"]
OUTPUT_HEIGHTS = {360, 480, 720, 1080}

OUTPUTS = {
    "vp8": ("webm", "video/webm"),
    "vp9": ("webm", "video/webm"),
    "h265": ("mp4", "video/mp4"),
    "av1": ("mp4", "video/mp4"),
}

app = FastAPI(
    title="P2 Video Converter",
    description=(
        "Convert videos to VP8, VP9, H.265, AV1, or an H.264 encoding ladder "
        "packaged as MP4 renditions or HLS."
    ),
)


@app.get("/health")
def health():
    return {"status": "ok"}


async def _process_upload(
    file: UploadFile, converter: Callable[..., bytes], *args: object
) -> bytes:
    video_bytes = await file.read()
    if not video_bytes:
        raise HTTPException(status_code=400, detail="Empty video")
    try:
        return await run_in_threadpool(converter, video_bytes, *args)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FFmpegError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/video/convert", summary="Convert a video to the requested codec")
async def convert_video(
    file: UploadFile = File(..., description="Input video in a supported container"),
    codec: Codec = Query(..., description="One of: vp8, vp9, h265, av1"),
    height: int | None = Query(
        None,
        description="Optional maximum output height: 360, 480, 720, or 1080",
    ),
):
    if height is not None and height not in OUTPUT_HEIGHTS:
        raise HTTPException(
            status_code=422,
            detail="Output height must be 360, 480, 720, or 1080",
        )
    conversion_args = (codec,) if height is None else (codec, height)
    output = await _process_upload(file, convert_with_ffmpeg, *conversion_args)
    extension, media_type = OUTPUTS[codec]
    return Response(
        content=output,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="converted-{codec}.{extension}"'
        },
    )


@app.post("/video/ladder", summary="Generate an H.264 resolution ladder")
async def create_encoding_ladder(
    file: UploadFile = File(..., description="Input video in a supported container"),
):
    output = await _process_upload(file, create_ladder_with_ffmpeg)
    return Response(
        content=output,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="encoding-ladder.zip"'
        },
    )


@app.post("/video/ladder/hls", summary="Package an H.264 encoding ladder as HLS")
async def create_hls_encoding_ladder(
    file: UploadFile = File(..., description="Input video in a supported container"),
):
    output = await _process_upload(file, create_hls_ladder_with_ffmpeg)
    return Response(
        content=output,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="hls-ladder.zip"'
        },
    )


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).parent / "static", html=True),
    name="frontend",
)
