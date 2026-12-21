"""Functional tests for the FastAPI endpoints."""

import io
import os

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image, JpegImagePlugin

from app import main


@pytest.fixture
def client():
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture
def image_bytes():
    pixels = np.random.default_rng(42).integers(
        0, 256, (48, 64, 3), dtype=np.uint8
    )
    output = io.BytesIO()
    Image.fromarray(pixels).save(output, format="PNG")
    return output.getvalue()


def upload(data):
    return {"file": ("sample.png", data, "image/png")}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_rgb_to_yuv(client):
    response = client.post("/color/rgb-to-yuv", json={"rgb": [255, 0, 0]})
    assert response.status_code == 200
    assert response.json()["yuv"] == pytest.approx([81.535, 90.26, 239.945])


def test_resize(client, image_bytes, monkeypatch):
    calls = []

    def resize(image, factor):
        with Image.open(io.BytesIO(image)) as source:
            calls.append((source.size, factor))
            resized = source.resize((round(source.width / factor), round(source.height / factor)))
            output = io.BytesIO()
            resized.save(output, format="PNG")
            return output.getvalue()

    monkeypatch.setattr(main, "resize_with_ffmpeg", resize)
    response = client.post("/image/resize?factor=2", files=upload(image_bytes))
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(response.content)) as image:
        assert image.size == (32, 24)
    assert calls == [((64, 48), 2.0)]


@pytest.mark.parametrize("mode, sampling", [("4:4:4", 0), ("4:2:2", 1), ("4:2:0", 2)])
def test_chroma(client, image_bytes, mode, sampling):
    response = client.post(
        "/image/chroma", files=upload(image_bytes), data={"subsampling": mode}
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    with Image.open(io.BytesIO(response.content)) as image:
        assert image.size == (64, 48)
        assert JpegImagePlugin.get_sampling(image) == sampling


def test_jpeg_encode(client, image_bytes):
    response = client.post("/jpeg/encode?quality=50", files=upload(image_bytes))
    assert response.status_code == 200
    result = response.json()
    assert result["size_bytes"] > 0
    assert result["psnr_db"] > 0


def test_battle(client, image_bytes, monkeypatch):
    expected = {
        "target_bytes": 1500,
        "jpeg": {"size_bytes": 1490, "psnr_db": 25.0, "ssim": 0.8},
        "jpeg2000": {"size_bytes": 1510, "psnr_db": 26.0, "ssim": 0.9},
    }
    calls = []

    def battle(image, target_bytes):
        calls.append((Image.open(io.BytesIO(image)).mode, target_bytes))
        return expected

    monkeypatch.setattr(main, "battle_with_ffmpeg", battle)
    response = client.post("/battle", files=upload(image_bytes), data={"target_bytes": 1500})
    assert response.status_code == 200
    assert response.json() == expected
    assert calls == [("L", 1500)]


@pytest.mark.parametrize(
    "path, data",
    [
        ("/image/resize", {}),
        ("/image/chroma", {"subsampling": "4:4:4"}),
        ("/jpeg/encode", {}),
        ("/battle", {"target_bytes": 1500}),
    ],
)
def test_invalid_image(client, path, data):
    response = client.post(path, files=upload(b"not an image"), data=data)
    assert response.status_code == 400


@pytest.mark.skipif(not os.environ.get("FFMPEG_URL"), reason="FFmpeg service not configured")
def test_resize_with_ffmpeg_container(client, image_bytes):
    response = client.post("/image/resize?factor=2", files=upload(image_bytes))
    assert response.status_code == 200
    assert Image.open(io.BytesIO(response.content)).size == (32, 24)


@pytest.mark.skipif(not os.environ.get("FFMPEG_URL"), reason="FFmpeg service not configured")
def test_battle_with_ffmpeg_container(client, image_bytes):
    response = client.post("/battle", files=upload(image_bytes), data={"target_bytes": 1500})
    assert response.status_code == 200
    result = response.json()
    assert result["target_bytes"] == 1500
    for codec in ("jpeg", "jpeg2000"):
        assert result[codec]["size_bytes"] > 0
        assert result[codec]["psnr_db"] is None or result[codec]["psnr_db"] > 0
        assert -1 <= result[codec]["ssim"] <= 1
