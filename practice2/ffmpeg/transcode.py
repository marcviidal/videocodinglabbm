"""Video codec profiles and FFmpeg conversion implementation for P2."""

import io
import json
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path


class TranscodeError(RuntimeError):
    """FFmpeg could not create the requested output."""


class TranscodeTimeout(RuntimeError):
    """Video probing or encoding exceeded its time limit."""


@dataclass(frozen=True)
class CodecProfile:
    encoder_args: tuple[str, ...]
    audio_encoder: str
    extension: str
    media_type: str
    muxer: str


@dataclass(frozen=True)
class VideoInfo:
    height: int
    has_audio: bool


CODEC_PROFILES = {
    "vp8": CodecProfile(
        encoder_args=(
            "-c:v", "libvpx",
            "-deadline", "good",
            "-cpu-used", "4",
            "-b:v", "1M",
        ),
        audio_encoder="libopus",
        extension="webm",
        media_type="video/webm",
        muxer="webm",
    ),
    "vp9": CodecProfile(
        encoder_args=(
            "-c:v", "libvpx-vp9",
            "-deadline", "good",
            "-cpu-used", "4",
            "-crf", "32",
            "-b:v", "0",
        ),
        audio_encoder="libopus",
        extension="webm",
        media_type="video/webm",
        muxer="webm",
    ),
    "h265": CodecProfile(
        encoder_args=(
            "-c:v", "libx265",
            "-preset", "medium",
            "-crf", "28",
            "-tag:v", "hvc1",
        ),
        audio_encoder="aac",
        extension="mp4",
        media_type="video/mp4",
        muxer="mp4",
    ),
    "av1": CodecProfile(
        encoder_args=(
            "-c:v", "libaom-av1",
            "-cpu-used", "6",
            "-crf", "35",
            "-b:v", "0",
            "-tag:v", "av01",
        ),
        audio_encoder="aac",
        extension="mp4",
        media_type="video/mp4",
        muxer="mp4",
    ),
}

ENCODING_LADDER = (
    ("1080p", 1920, 1080, 5000),
    ("720p", 1280, 720, 2800),
    ("480p", 854, 480, 1400),
    ("360p", 640, 360, 800),
)


def profile_for(codec: str) -> CodecProfile:
    try:
        return CODEC_PROFILES[codec]
    except KeyError as exc:
        raise ValueError("Unsupported codec; choose vp8, vp9, h265, or av1") from exc


def _validate_video(source: Path) -> VideoInfo:
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "stream=codec_type,height",
                "-of", "json",
                str(source),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        raise TranscodeTimeout("Video probing timed out") from exc
    except OSError as exc:
        raise TranscodeError("Could not start ffprobe") from exc

    if result.returncode != 0:
        raise ValueError("Input is not a readable video")
    try:
        streams = json.loads(result.stdout).get("streams", [])
    except (json.JSONDecodeError, AttributeError) as exc:
        raise TranscodeError("ffprobe returned invalid output") from exc
    video_stream = next(
        (stream for stream in streams if stream.get("codec_type") == "video"),
        None,
    )
    if video_stream is None:
        raise ValueError("Input contains no video stream")
    try:
        height = int(video_stream["height"])
    except (KeyError, TypeError, ValueError) as exc:
        raise TranscodeError("ffprobe returned invalid video dimensions") from exc
    return VideoInfo(
        height=height,
        has_audio=any(stream.get("codec_type") == "audio" for stream in streams),
    )


def _encode_video_file(
    source: Path,
    output: Path,
    video_filter: str,
    encoder_args: tuple[str, ...],
    audio_encoder: str,
    audio_bitrate: str,
    muxer: str,
) -> None:
    command = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-v", "error",
        "-y",
        "-i", str(source),
        "-map", "0:v:0",
        "-map", "0:a?",
        "-vf", video_filter,
        *encoder_args,
        "-pix_fmt", "yuv420p",
        "-c:a", audio_encoder,
        "-b:a", audio_bitrate,
    ]
    if muxer == "mp4":
        command.extend(["-movflags", "+faststart"])
    command.extend(["-f", muxer, str(output)])

    _run_ffmpeg(command)
    if not output.is_file() or output.stat().st_size == 0:
        raise TranscodeError("FFmpeg did not produce an output video")


def _run_ffmpeg(command: list[str]) -> None:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            check=False,
            timeout=300,
        )
    except subprocess.TimeoutExpired as exc:
        raise TranscodeTimeout("Video conversion timed out") from exc
    except OSError as exc:
        raise TranscodeError("Could not start FFmpeg") from exc

    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise TranscodeError(detail or "FFmpeg conversion failed")


def transcode_video(video: bytes, codec: str, height: int | None = None) -> bytes:
    if not video:
        raise ValueError("Empty video")
    if height is not None and height not in {360, 480, 720, 1080}:
        raise ValueError("Output height must be 360, 480, 720, or 1080")
    profile = profile_for(codec)

    with tempfile.TemporaryDirectory(prefix="p2_video_") as directory:
        root = Path(directory)
        source = root / "input"
        output = root / f"converted.{profile.extension}"
        source.write_bytes(video)
        video_info = _validate_video(source)
        video_filter = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
        if height is not None:
            output_height = min(height, video_info.height)
            video_filter = (
                f"scale=-2:{output_height},"
                "pad=ceil(iw/2)*2:ceil(ih/2)*2"
            )
        _encode_video_file(
            source,
            output,
            video_filter,
            profile.encoder_args,
            profile.audio_encoder,
            "128k",
            profile.muxer,
        )
        return output.read_bytes()


def transcode_ladder(video: bytes) -> bytes:
    if not video:
        raise ValueError("Empty video")

    with tempfile.TemporaryDirectory(prefix="p2_ladder_") as directory:
        root = Path(directory)
        source = root / "input"
        source.write_bytes(video)
        _validate_video(source)

        outputs = []
        for name, _width, height, bitrate in ENCODING_LADDER:
            output = root / f"{name}.mp4"
            _encode_video_file(
                source,
                output,
                f"scale=-2:{height},pad=ceil(iw/2)*2:ceil(ih/2)*2",
                (
                    "-c:v", "libx264",
                    "-preset", "medium",
                    "-b:v", f"{bitrate}k",
                ),
                "aac",
                "128k",
                "mp4",
            )
            outputs.append(output)

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
            for output in outputs:
                zipped.write(output, output.name)
        return archive.getvalue()


def transcode_hls_ladder(video: bytes) -> bytes:
    if not video:
        raise ValueError("Empty video")

    with tempfile.TemporaryDirectory(prefix="p2_hls_") as directory:
        root = Path(directory)
        source = root / "input"
        source.write_bytes(video)
        video_info = _validate_video(source)

        for name, width, height, bitrate in ENCODING_LADDER:
            rendition_dir = root / name
            rendition_dir.mkdir()
            playlist = rendition_dir / "index.m3u8"
            command = [
                "ffmpeg",
                "-hide_banner",
                "-nostdin",
                "-v", "error",
                "-y",
                "-i", str(source),
                "-map", "0:v:0",
                "-map", "0:a?",
                "-vf",
                (
                    f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                    f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
                ),
                "-c:v", "libx264",
                "-preset", "medium",
                "-profile:v", "high",
                "-level:v", "4.2",
                "-b:v", f"{bitrate}k",
                "-maxrate", f"{int(bitrate * 1.2)}k",
                "-bufsize", f"{bitrate * 2}k",
                "-force_key_frames", "expr:gte(t,n_forced*4)",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "128k",
                "-f", "hls",
                "-hls_time", "4",
                "-hls_playlist_type", "vod",
                "-hls_flags", "independent_segments",
                "-hls_segment_filename",
                str(rendition_dir / "segment_%03d.ts"),
                str(playlist),
            ]
            _run_ffmpeg(command)
            if not playlist.is_file() or playlist.stat().st_size == 0:
                raise TranscodeError(f"FFmpeg did not produce the {name} HLS playlist")

            playlist_lines = playlist.read_text(encoding="utf-8").splitlines()
            playlist.write_text(
                "\n".join(
                    Path(line).name if line and not line.startswith("#") else line
                    for line in playlist_lines
                )
                + "\n",
                encoding="utf-8",
            )

        master_lines = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-INDEPENDENT-SEGMENTS"]
        codecs = (
            "avc1.64002a,mp4a.40.2"
            if video_info.has_audio
            else "avc1.64002a"
        )
        audio_bitrate = 128 if video_info.has_audio else 0
        for name, width, height, bitrate in ENCODING_LADDER:
            peak_bandwidth = int(
                (bitrate * 1.2 + audio_bitrate) * 1000 * 1.05
            )
            master_lines.extend(
                [
                    (
                        f'#EXT-X-STREAM-INF:BANDWIDTH={peak_bandwidth},'
                        f'RESOLUTION={width}x{height},'
                        f'CODECS="{codecs}"'
                    ),
                    f"{name}/index.m3u8",
                ]
            )
        (root / "master.m3u8").write_text(
            "\n".join(master_lines) + "\n",
            encoding="utf-8",
        )

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
            for path in root.rglob("*"):
                if path.is_file() and path != source:
                    zipped.write(path, path.relative_to(root).as_posix())
        return archive.getvalue()
