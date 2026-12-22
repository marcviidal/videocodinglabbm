"""Video worker and API tests using a generated, short clip."""

import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from app import main
from ffmpeg.video import process_video


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("Local FFmpeg and ffprobe are required")
    path = tmp_path_factory.mktemp("video") / "sample.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
        "testsrc2=size=128x96:rate=12", "-f", "lavfi", "-i",
        "sine=frequency=440:sample_rate=48000", "-t", "1",
        "-c:v", "libx264", "-c:a", "aac", str(path),
    ], check=True, timeout=60)
    return path.read_bytes()


@pytest.mark.parametrize("operation,params", [
    ("resolution", {"width": 64, "height": 48}),
    ("chroma", {"sampling": "444"}),
    ("chroma", {"sampling": "422"}),
    ("chroma", {"sampling": "420"}),
    ("container", {}), ("motion", {}), ("histogram", {}),
    ("encode-gop", {"g": 6, "bf": 2}),
])
def test_video_encoding(clip, tmp_path, operation, params):
    output = process_video(clip, operation, params)
    assert output
    path = tmp_path / "output.mp4"
    path.write_bytes(output)
    info = process_video(output, "info", {})
    assert any(s["codec_type"] == "video" for s in info["streams"])
    if operation == "resolution":
        stream = next(s for s in info["streams"] if s["codec_type"] == "video")
        assert (stream["width"], stream["height"]) == (64, 48)
    if operation == "chroma":
        assert info["streams"][0]["pix_fmt"] == "yuv" + params["sampling"] + "p"
    if operation == "container":
        tracks = process_video(output, "tracks", {})
        assert tracks["count"] == 4
        assert [s["codec"] for s in tracks["tracks"]] == [
            "h264", "aac", "mp3", "ac3"
        ]


def test_gop(clip):
    frames = process_video(clip, "gop", {})["frames"]
    assert frames and frames[0]["type"] == "I"
    assert all(int(frame["size_bytes"]) > 0 for frame in frames)


@pytest.mark.parametrize("route,query", [
    ("resolution", "?width=64&height=48"), ("chroma", "?sampling=422"),
    ("info", ""), ("container", ""), ("tracks", ""), ("motion", ""),
    ("histogram", ""), ("gop", ""), ("encode-gop", "?g=6&bf=2"),
])
def test_video_routes(monkeypatch, route, query):
    calls = []

    def worker(data, operation, **params):
        calls.append((data, operation, params))
        return {"ok": True}

    monkeypatch.setattr(main, "process_video", worker)
    response = TestClient(main.app).post(
        "/video/" + route + query,
        files={"file": ("sample.mp4", b"video", "video/mp4")},
    )
    assert response.status_code == 200
    assert calls[0][:2] == (b"video", route)
