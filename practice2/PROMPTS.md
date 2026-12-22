# P2 implementation log

Detailed task notes and validation results: [P2 Exercise1-log.md](<P2 Exercise1-log.md>).

## Request

Create a separate P2 endpoint that converts an uploaded input video to VP8,
VP9, H.265, or AV1 while reusing suitable patterns from the earlier work.

## API decision

The user selected one codec per request:
`POST /video/convert?codec=vp8|vp9|h265|av1`.

## Implementation

P2 is isolated under `practice2/`. Its FastAPI API forwards video bytes to a
dedicated FFmpeg worker, following the API/client/worker separation used by
P1 and S2. VP8 and VP9 outputs use WebM; H.265 and AV1 use MP4. Optional
audio is transcoded to a codec supported by the selected container.

## Verification

- `docker compose run --rm api pytest -q`: 14 passed.
- Generated a 0.75-second synthetic H.264/AAC input and sent it through the
  live P2 HTTP endpoint for each codec.
- ffprobe confirmed VP8/WebM/Opus, VP9/WebM/Opus, H.265 MP4/AAC, and AV1
  MP4/AAC. Each output used `yuv420p`.
- A video-only Matroska input converted to VP8 without adding an audio
  stream. Invalid input returned HTTP 400.
- Encoder availability was confirmed in the Debian FFmpeg worker image.
