"""Isolated candidate implementation for the Practice 1 histogram operation."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool


app = FastAPI(title="Independent histogram candidate")


class HistogramCandidateError(RuntimeError):
    """The candidate could not process the uploaded video."""


def process_histogram(video_bytes: bytes) -> bytes:
    """Apply FFmpeg's stacked YUV histogram and return an MP4."""
    if not isinstance(video_bytes, bytes):
        raise TypeError("video_bytes must be bytes")
    if not video_bytes:
        raise ValueError("Empty video")
    if shutil.which("ffmpeg") is None:
        raise HistogramCandidateError("FFmpeg executable not found")

    with tempfile.TemporaryDirectory(prefix="histogram_candidate_") as directory:
        source = Path(directory) / "input.mp4"
        output = Path(directory) / "output.mp4"
        source.write_bytes(video_bytes)

        command = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-map",
            "0:a?",
            "-vf",
            "format=yuv444p,histogram=display_mode=stack:levels_mode=linear",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-write_tmcd",
            "0",
            "-movflags",
            "+faststart",
            str(output),
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                timeout=300,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise HistogramCandidateError(
                "FFmpeg histogram processing timed out"
            ) from exc
        except OSError as exc:
            raise HistogramCandidateError(
                f"Could not start FFmpeg: {exc}"
            ) from exc

        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", errors="replace").strip()
            raise HistogramCandidateError(
                f"FFmpeg histogram processing failed"
                f"{': ' + detail if detail else ''}"
            )
        if not output.is_file() or output.stat().st_size == 0:
            raise HistogramCandidateError(
                "FFmpeg did not produce a valid output MP4"
            )
        return output.read_bytes()


@app.post("/video/histogram")
async def video_histogram(file: UploadFile = File(...)):
    video_bytes = await file.read()
    if not video_bytes:
        raise HTTPException(status_code=400, detail="Empty video")
    try:
        result = await run_in_threadpool(process_histogram, video_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HistogramCandidateError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return Response(
        result,
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="histogram.mp4"'},
    )
