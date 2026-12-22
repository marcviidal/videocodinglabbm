# P2 Exercise 1 — Task log

## Goal

Create a separate P2 endpoint that converts uploaded input videos to VP8,
VP9, H.265, or AV1, reusing useful patterns from the earlier labs without
mixing P2 implementation into P1 or S2.

## API decision

The endpoint converts one selected codec per request:

```text
POST /video/convert?codec=vp8|vp9|h265|av1
```

The P2 API is exposed on host port 8002. VP8 and VP9 return WebM; H.265 and
AV1 return MP4. The first video stream is converted. Optional audio is
transcoded to Opus for WebM and AAC for MP4. Other stream types are omitted.
Odd dimensions are padded by at most one pixel for `yuv420p`.

## Implementation

Created an independent `practice2/` Compose project using the API/client/
FFmpeg-worker structure already used by P1 and S2:

- `app/main.py` validates the request and returns the selected media type.
- `services/ffmpeg_client.py` forwards bytes to the worker and maps errors.
- `ffmpeg/transcode.py` probes input and selects the encoder/container.
- `ffmpeg/server.py` exposes the worker endpoint.
- `tests/` covers API behavior and worker command selection.
- `README.md` documents startup and all four curl requests.

Empty or unreadable videos return HTTP 400. Unsupported codec query values
are rejected by FastAPI; FFmpeg worker failures are surfaced as HTTP 502.

## Verification

From `practice2/`:

```powershell
docker compose run --rm api pytest -q
docker compose run --rm ffmpeg python3 -m py_compile server.py transcode.py
```

Results: **14 tests passed**; worker modules compiled successfully. The test
run reported two dependency deprecation warnings.

A generated 0.75-second H.264/AAC clip was sent through the live HTTP endpoint
for every codec. ffprobe verified the encoded video/audio streams:

| Selection | Output bytes | ffprobe video | Container | Audio |
| --- | ---: | --- | --- | --- |
| VP8 | 25,306 | VP8, yuv420p | WebM | Opus |
| VP9 | 19,017 | VP9, yuv420p | WebM | Opus |
| H.265 | 18,444 | HEVC, yuv420p | MP4 | AAC |
| AV1 | 16,678 | AV1, yuv420p | MP4 | AAC |

A video-only Matroska input also converted to VP8 without an audio stream.
Invalid input returned HTTP 400. The P2 Compose stack was stopped after
verification; no generated video was added to the repository.
