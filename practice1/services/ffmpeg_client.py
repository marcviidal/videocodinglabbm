"""HTTP client for the FFmpeg container."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class FFmpegError(Exception):
    """The FFmpeg service could not complete a request."""


def resize_with_ffmpeg(image: bytes, factor: float) -> bytes:
    base_url = os.environ.get("FFMPEG_URL", "http://ffmpeg:8001").rstrip("/")
    query = urlencode({"factor": factor})
    request = Request(
        f"{base_url}/resize?{query}",
        data=image,
        headers={"Content-Type": "image/png"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=65) as response:
            return response.read()
    except (HTTPError, URLError, TimeoutError) as exc:
        raise FFmpegError("FFmpeg service could not resize the image") from exc


def battle_with_ffmpeg(image: bytes, target_bytes: int) -> dict:
    base_url = os.environ.get("FFMPEG_URL", "http://ffmpeg:8001").rstrip("/")
    query = urlencode({"target_bytes": target_bytes})
    request = Request(
        f"{base_url}/battle?{query}",
        data=image,
        headers={"Content-Type": "image/png"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=240) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise FFmpegError("FFmpeg service could not compare the codecs") from exc
