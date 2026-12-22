# P2 — Video Codec Converter

P2 is a separate project from P1 and the S2 lab. It reuses their FastAPI,
FFmpeg worker, Docker Compose, and testing patterns without adding P2 code to
the earlier projects.

`POST /video/convert?codec=...` accepts one video upload and converts it to
one selected codec per request. Optionally add `height=360|480|720|1080` to
scale the output while preserving aspect ratio. Smaller inputs are not
upscaled; omitting `height` keeps the source resolution.

| `codec` | Video encoder | Output container |
| --- | --- | --- |
| `vp8` | libvpx | WebM |
| `vp9` | libvpx-vp9 | WebM |
| `h265` | libx265 (H.265/HEVC) | MP4 |
| `av1` | libaom-av1 | MP4 |

The first video stream is converted. If an audio stream is present, it is
transcoded to Opus for WebM or AAC for MP4. Inputs without audio are accepted.
Subtitles and other non-video/audio streams are not included in the output.
Odd frame dimensions are padded by at most one pixel so the output can use
the broadly supported `yuv420p` pixel format. Empty or unreadable inputs
return HTTP 400; worker failures return HTTP 502.

## Run

From this directory, start the API and FFmpeg worker:

```powershell
docker compose up --build -d
```

The P2 API is available at [http://localhost:8002](http://localhost:8002);
interactive docs are at [http://localhost:8002/docs](http://localhost:8002/docs).
The P1 and S2 projects retain their existing ports and files.

The web frontend is served at [http://localhost:8002/](http://localhost:8002/).
Upload a video, choose a codec or the MP4 ladder, follow upload/processing
status, preview the result, and download the output. Ladder ZIPs can be
previewed one rendition at a time.

Convert a file from PowerShell (run from the repository root):

```powershell
curl.exe -X POST "http://localhost:8002/video/convert?codec=vp8" -F "file=@practice2/data/input.mp4" -o practice2/data/output-vp8.webm
curl.exe -X POST "http://localhost:8002/video/convert?codec=vp9" -F "file=@practice2/data/input.mp4" -o practice2/data/output-vp9.webm
curl.exe -X POST "http://localhost:8002/video/convert?codec=h265" -F "file=@practice2/data/input.mp4" -o practice2/data/output-h265.mp4
curl.exe -X POST "http://localhost:8002/video/convert?codec=av1" -F "file=@practice2/data/input.mp4" -o practice2/data/output-av1.mp4
curl.exe -X POST "http://localhost:8002/video/convert?codec=vp9&height=720" -F "file=@practice2/data/input.mp4" -o practice2/data/output-vp9-720p.webm
```

Stop the P2 services with `docker compose down` from `practice2/`.

## Tests

```powershell
docker compose run --rm api pytest -q
```

The API tests cover codec selection, response containers, input validation,
and worker errors. Worker argument tests verify encoder, muxer, and audio
selection; the FFmpeg container can be exercised through the API for a real
end-to-end conversion.

## Encoding ladder

`POST /video/ladder` accepts the same multipart `file` upload and returns a ZIP
containing H.264 MP4 renditions:

| Height | Video bitrate |
|---:|---:|
| 1080p | 5,000 kb/s |
| 720p | 2,800 kb/s |
| 480p | 1,400 kb/s |
| 360p | 800 kb/s |

H.264/MP4 is broadly supported, and the descending resolutions and bitrates
provide quality choices for different screen sizes and network speeds. Audio,
when present, is encoded as AAC at 128 kb/s in each rendition.

From the repository root:

```powershell
curl.exe -X POST "http://localhost:8002/video/ladder" -F "file=@practice2/data/input.mp4" -o practice2/data/encoding-ladder.zip
```

### HLS package and player demo

`POST /video/ladder/hls` returns a ZIP containing `master.m3u8`, four variant
playlists, and four-second MPEG-TS segments. Keyframes are aligned so playback
can switch between 1080p (5,000 kb/s), 720p (2,800 kb/s), 480p (1,400 kb/s),
and 360p (800 kb/s) renditions.

From the repository root, create and extract the package:

```powershell
curl.exe -X POST "http://localhost:8002/video/ladder/hls" -F "file=@practice2/data/Big_Buck_Bunny_1080_20s_20MB.mp4" -o practice2/data/hls-ladder.zip
Expand-Archive -Path practice2/data/hls-ladder.zip -DestinationPath practice2/data/hls-demo -Force
python -m http.server 8765
```

Open [http://localhost:8765/practice2/hls-player.html](http://localhost:8765/practice2/hls-player.html),
start playback, and select a rendition in **Playback quality**. The player
uses hls.js in browsers without native HLS support.
