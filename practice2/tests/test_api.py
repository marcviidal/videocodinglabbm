"""Tests for the P2 video conversion API."""

import pytest
from fastapi.testclient import TestClient

from app import main
from services.ffmpeg_client import FFmpegError


@pytest.fixture
def client():
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.mark.parametrize(
    ("codec", "media_type", "extension"),
    [
        ("vp8", "video/webm", "webm"),
        ("vp9", "video/webm", "webm"),
        ("h265", "video/mp4", "mp4"),
        ("av1", "video/mp4", "mp4"),
    ],
)
def test_convert_video_response(client, monkeypatch, codec, media_type, extension):
    calls = []

    def convert(video, selected_codec, height):
        calls.append((video, selected_codec, height))
        return b"encoded-video"

    monkeypatch.setattr(main, "convert_with_ffmpeg", convert)
    response = client.post(
        f"/video/convert?codec={codec}",
        files={"file": ("sample.mov", b"source-video", "video/quicktime")},
    )

    assert response.status_code == 200
    assert response.content == b"encoded-video"
    assert response.headers["content-type"] == media_type
    assert response.headers["content-disposition"] == (
        f'attachment; filename="converted-{codec}.{extension}"'
    )
    assert calls == [(b"source-video", codec, None)]


def test_convert_video_accepts_output_height(client, monkeypatch):
    calls = []

    def convert(video, selected_codec, height):
        calls.append((video, selected_codec, height))
        return b"encoded-video"

    monkeypatch.setattr(main, "convert_with_ffmpeg", convert)
    response = client.post(
        "/video/convert?codec=vp8&height=720",
        files={"file": ("sample.mp4", b"source-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert calls == [(b"source-video", "vp8", 720)]


def test_convert_video_rejects_unsupported_output_height(client):
    response = client.post(
        "/video/convert?codec=vp8&height=540",
        files={"file": ("sample.mp4", b"source-video", "video/mp4")},
    )

    assert response.status_code == 422


def test_empty_video_is_rejected(client):
    response = client.post(
        "/video/convert?codec=vp8",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_unsupported_codec_is_rejected(client):
    response = client.post(
        "/video/convert?codec=h264",
        files={"file": ("sample.mp4", b"video", "video/mp4")},
    )

    assert response.status_code == 422


def test_invalid_video_from_worker_is_rejected(client, monkeypatch):
    def convert(_video, _codec, _height):
        raise ValueError("Input is not a readable video")

    monkeypatch.setattr(main, "convert_with_ffmpeg", convert)
    response = client.post(
        "/video/convert?codec=vp8",
        files={"file": ("sample.mp4", b"invalid", "video/mp4")},
    )

    assert response.status_code == 400


def test_worker_failure_returns_bad_gateway(client, monkeypatch):
    def convert(_video, _codec, _height):
        raise FFmpegError("FFmpeg worker unavailable")

    monkeypatch.setattr(main, "convert_with_ffmpeg", convert)
    response = client.post(
        "/video/convert?codec=vp8",
        files={"file": ("sample.mp4", b"video", "video/mp4")},
    )

    assert response.status_code == 502


def test_encoding_ladder_returns_zip(client, monkeypatch):
    calls = []

    def create_ladder(video):
        calls.append(video)
        return b"zip-archive"

    monkeypatch.setattr(main, "create_ladder_with_ffmpeg", create_ladder)
    response = client.post(
        "/video/ladder",
        files={"file": ("sample.mp4", b"source-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.content == b"zip-archive"
    assert response.headers["content-type"] == "application/zip"
    assert response.headers["content-disposition"] == (
        'attachment; filename="encoding-ladder.zip"'
    )
    assert calls == [b"source-video"]


def test_empty_ladder_video_is_rejected(client):
    response = client.post(
        "/video/ladder",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_hls_ladder_returns_zip(client, monkeypatch):
    calls = []

    def create_hls_ladder(video):
        calls.append(video)
        return b"hls-zip"

    monkeypatch.setattr(main, "create_hls_ladder_with_ffmpeg", create_hls_ladder)
    response = client.post(
        "/video/ladder/hls",
        files={"file": ("sample.mp4", b"source-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.content == b"hls-zip"
    assert response.headers["content-type"] == "application/zip"
    assert response.headers["content-disposition"] == (
        'attachment; filename="hls-ladder.zip"'
    )
    assert calls == [b"source-video"]


def test_frontend_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"FrameForge" in response.content
