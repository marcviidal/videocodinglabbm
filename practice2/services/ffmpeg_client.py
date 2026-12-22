"""HTTP client for the P2 FFmpeg conversion worker."""

import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class FFmpegError(Exception):
    """The FFmpeg worker could not complete the conversion."""


def _post_video(path: str, video: bytes, timeout: int = 330) -> bytes:
    base_url = os.environ.get("FFMPEG_URL", "http://ffmpeg:8001").rstrip("/")
    request = Request(
        f"{base_url}{path}",
        data=video,
        headers={"Content-Type": "application/octet-stream"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.read()
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        if exc.code == 400:
            raise ValueError(detail or "Invalid video or codec") from exc
        raise FFmpegError(detail or "FFmpeg conversion failed") from exc
    except (URLError, TimeoutError) as exc:
        raise FFmpegError("FFmpeg worker unavailable") from exc


def convert_with_ffmpeg(video: bytes, codec: str, height: int | None = None) -> bytes:
    params = {"codec": codec}
    if height is not None:
        params["height"] = str(height)
    query = urlencode(params)
    return _post_video(f"/convert?{query}", video)


def create_ladder_with_ffmpeg(video: bytes) -> bytes:
    return _post_video("/ladder", video, timeout=1200)


def create_hls_ladder_with_ffmpeg(video: bytes) -> bytes:
    return _post_video("/ladder/hls", video, timeout=1200)
