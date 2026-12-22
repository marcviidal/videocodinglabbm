"""Unit tests for FFmpeg argument selection and worker validation."""

import json
import subprocess
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

from ffmpeg import transcode


@pytest.mark.parametrize(
    ("codec", "encoder", "muxer", "audio_encoder"),
    [
        ("vp8", "libvpx", "webm", "libopus"),
        ("vp9", "libvpx-vp9", "webm", "libopus"),
        ("h265", "libx265", "mp4", "aac"),
        ("av1", "libaom-av1", "mp4", "aac"),
    ],
)
def test_transcode_uses_requested_codec(
    monkeypatch, codec, encoder, muxer, audio_encoder
):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if command[0] == "ffprobe":
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps(
                    {"streams": [{"codec_type": "video", "height": 1080}]}
                ),
                stderr="",
            )
        output_path = command[-1]
        with open(output_path, "wb") as output:
            output.write(b"encoded-video")
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(transcode.subprocess, "run", run)
    result = transcode.transcode_video(b"source-video", codec)

    assert result == b"encoded-video"
    encode_command = calls[1]
    assert ["-c:v", encoder] == encode_command[
        encode_command.index("-c:v"):encode_command.index("-c:v") + 2
    ]
    assert ["-c:a", audio_encoder] == encode_command[
        encode_command.index("-c:a"):encode_command.index("-c:a") + 2
    ]
    assert ["-f", muxer] == encode_command[
        encode_command.index("-f"):encode_command.index("-f") + 2
    ]
    assert "-map" in encode_command and "0:a?" in encode_command
    assert "-vf" in encode_command and "pad=ceil(iw/2)*2:ceil(ih/2)*2" in encode_command


def test_transcode_rejects_input_without_video_stream(monkeypatch):
    def run(command, **kwargs):
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps({"streams": []}),
            stderr="",
        )

    monkeypatch.setattr(transcode.subprocess, "run", run)
    with pytest.raises(ValueError, match="no video stream"):
        transcode.transcode_video(b"audio-only", "vp8")


def test_transcode_rejects_unknown_codec():
    with pytest.raises(ValueError, match="Unsupported codec"):
        transcode.transcode_video(b"video", "h264")


@pytest.mark.parametrize(
    ("input_height", "requested_height", "expected_height"),
    [(1080, 720, 720), (480, 720, 480)],
)
def test_transcode_scales_without_upscaling(
    monkeypatch, input_height, requested_height, expected_height
):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        if command[0] == "ffprobe":
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps(
                    {"streams": [{"codec_type": "video", "height": input_height}]}
                ),
                stderr="",
            )
        with open(command[-1], "wb") as output:
            output.write(b"encoded-video")
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(transcode.subprocess, "run", run)
    transcode.transcode_video(b"source-video", "vp8", requested_height)

    encode_command = commands[1]
    video_filter = encode_command[encode_command.index("-vf") + 1]
    assert f"scale=-2:{expected_height}" in video_filter


def test_transcode_rejects_unsupported_output_height():
    with pytest.raises(ValueError, match="Output height"):
        transcode.transcode_video(b"video", "vp8", 540)


def test_transcode_ladder_creates_four_mp4_renditions(monkeypatch):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        if command[0] == "ffprobe":
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps(
                    {"streams": [{"codec_type": "video", "height": 1080}]}
                ),
                stderr="",
            )
        with open(command[-1], "wb") as output:
            output.write(b"encoded-rendition")
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(transcode.subprocess, "run", run)
    archive = transcode.transcode_ladder(b"source-video")

    with zipfile.ZipFile(BytesIO(archive)) as zipped:
        assert zipped.namelist() == [
            "1080p.mp4",
            "720p.mp4",
            "480p.mp4",
            "360p.mp4",
        ]
    encode_commands = [command for command in commands if command[0] == "ffmpeg"]
    assert len(encode_commands) == 4
    assert all("-c:v" in command and "libx264" in command for command in encode_commands)
    assert all("-b:v" in command for command in encode_commands)
    assert all("-f" in command and "mp4" in command for command in encode_commands)


def test_transcode_hls_ladder_packages_master_and_renditions(monkeypatch):
    def run(command, **kwargs):
        if command[0] == "ffprobe":
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps(
                    {"streams": [{"codec_type": "video", "height": 1080}]}
                ),
                stderr="",
            )
        playlist = Path(command[-1])
        playlist.write_text("#EXTM3U\n#EXTINF:4.0,\nsegment_000.ts\n")
        segment_pattern = command[command.index("-hls_segment_filename") + 1]
        Path(segment_pattern.replace("%03d", "000")).write_bytes(b"segment")
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(transcode.subprocess, "run", run)
    archive = transcode.transcode_hls_ladder(b"source-video")

    with zipfile.ZipFile(BytesIO(archive)) as zipped:
        names = set(zipped.namelist())
        assert "master.m3u8" in names
        for name in ("1080p", "720p", "480p", "360p"):
            assert f"{name}/index.m3u8" in names
            assert f"{name}/segment_000.ts" in names
        master = zipped.read("master.m3u8").decode("utf-8")
        assert "#EXT-X-STREAM-INF" in master
        assert "RESOLUTION=1920x1080" in master
        assert 'CODECS="avc1.64002a"' in master
