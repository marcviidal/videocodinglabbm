# AI context

## Project

A FastAPI image and video processing service. P1 is "JPEG as a Service". S2 (MPEG-4 lab) adds video features to the same application: **new features are new endpoints**.

## Architecture

```text
client -> api (FastAPI, port 8000) -> HTTP -> ffmpeg service (port 8001, Compose network)
```

| Path | Contents |
|---|---|
| `first_seminar/first_seminar.py` | Standalone seminar script. Sibling directories hold source images and examples. |
| `practice1/app/main.py` | All FastAPI routes: P1 image operations and S2 video routes |
| `practice1/services/` | Color conversion, 8×8 codec, zigzag, RLE, DWT, PSNR, resize |
| `practice1/services/ffmpeg_client.py` | HTTP client for the FFmpeg service |
| `practice1/ffmpeg/server.py` | FFmpeg HTTP service, shared by image and video processing |
| `practice1/ffmpeg/battle.py` | JPEG vs JPEG2000 size and metric comparison |
| `practice1/s2/` | S2 documentation, prompts, evidence, evidence-collection script, video tests and an isolated histogram candidate (not the running route) |
| `practice2/` | Separate P2 video-conversion API, FFmpeg worker, Compose setup, tests, and implementation log |
| `compose.yaml` | Starts `api` and `ffmpeg`. `api` waits for the FFmpeg health check. |

Color conversion, chroma and mini-JPEG for **images** run locally in the API.

## Conventions

- Python only, unless an exception is justified.
- Follow PEP 8 and comment code so it is understandable.
- Cite the source in a comment for any code copied from the internet.
- Route handling goes in `app/main.py`, reusable operations in `services/`.
- Keep P2 implementation under `practice2/`; its endpoint sends work through its own client and FFmpeg worker rather than modifying P1/S2.
- Use NumPy for numerical work and Pillow for image loading and encoding. Apply EXIF transpose to uploaded images before processing.
- Preserve existing API field names, response formats and parameter bounds.
  - Image resize returns PNG. Image chroma returns JPEG.
  - Mini-JPEG and battle return JSON. A null PSNR means lossless reconstruction.
- Keep dependencies pinned where `practice1/requirements.txt` pins them.
- Keep videos, large media and caches out of Git (`.gitignore`). **Never commit a video.**

## Calling FFmpeg

- From the API, go through `services/ffmpeg_client.py`. Do not run FFmpeg from a route.
- `resize_with_ffmpeg(image_bytes, factor)` divides each dimension by `factor`.
- `battle_with_ffmpeg(image_bytes, target_bytes)` reports the actual encoded sizes closest to the target.
- Both post PNG bytes to `/resize` or `/battle`, using `FFMPEG_URL` (default `http://ffmpeg:8001`).
- These calls block, so the API runs them in a thread pool. `FFmpegError` maps to HTTP 502.
- Inside the FFmpeg service, pass `subprocess` argument lists, never a shell string.
- Image resize streams through stdin/stdout. Battle uses a temporary directory per request and reads PSNR and SSIM from FFmpeg output.
- S2 video processing also runs in this service. Read the existing video routes and client functions and follow their pattern.
- P2 uses the same API/client/worker separation in its own Compose project. `POST /video/convert` accepts one `codec` (`vp8`, `vp9`, `h265`, or `av1`) per request.
- Exception: `services/resize.py` has a direct file-based helper used by its unit test. It needs `ffmpeg` on `PATH`.

## Run and test

From the repository root (PowerShell):

```powershell
cd practice1
docker compose up --build -d
docker compose run --rm api pytest
docker compose run --rm api pytest --cov=app --cov=services --cov-report=term-missing
docker compose down
```

- Swagger: <http://localhost:8000/docs>. Request examples: `practice1/README.md`.
- P1 tests go in `practice1/tests/`, S2 tests in `practice1/s2/tests/`. Check that the pytest output includes both.
- Without Docker: install `requirements.txt` and run `python -m pytest` from `practice1`.
- P2 has its own Compose project: from the repository root, run `docker compose -f practice2/compose.yaml up --build -d`, then `docker compose -f practice2/compose.yaml run --rm api pytest -q`.
- API unit tests use `TestClient` and monkeypatch the FFmpeg client.
- Container integration tests run only when `FFMPEG_URL` is set and reachable (Compose sets it). A skipped test is not a passed test.

## S2 requirements

| Ex | Feature | Evidence to deliver |
|---|---|---|
| 1 | AI context file; same agent task with and without it | This file and the comparison |
| 2 | Change the resolution of Big Buck Bunny (BBB) | Endpoint and prompt |
| 3 | Change video chroma subsampling | Endpoint, prompt, sizes for 4:4:4, 4:2:2, 4:2:0 |
| 4 | Video info: at least 5 relevant fields, from `ffprobe` JSON output | Endpoint and example JSON |
| 5 | 20 s BBB cut; one MP4 with the video plus AAC mono, MP3 stereo (lower bitrate) and AC3 | Endpoint and `ffprobe` output showing 4 tracks |
| 6 | Count MP4 tracks, with type and codec of each | Endpoint tested on the Ex 5 MP4 |
| 7 | Video showing macroblocks **and** motion vectors | Video, the first command the AI gave, and what was wrong with it |
| 8 | Video showing the YUV histogram (`histogram` filter) | Endpoint and screenshot |
| 9 | Frame type sequence (I/P/B) and size of each frame; compare `-g` and `-bf` values | JSON or chart, and a paragraph written by the student |
| 10 | One endpoint generated by 2 different AIs | Comparison table (works, lines of code, tests, fix time) and verdict |

Optional: prompt golf, and extending the P1 GitHub Actions workflow to the S2 tests.

Every exercise also needs its prompts or agent log in `PROMPTS.md` and proof that it works. Each is graded half on working and half on the log and verification. Delivery is a GitHub link shared in Aula Global.

## P2 requirements

- Keep P2 code, tests, Compose configuration, and documentation in `practice2/`.
- `POST /video/convert?codec=vp8|vp9|h265|av1` converts one uploaded video to the selected codec.
- VP8/VP9 return WebM; H.265/AV1 return MP4. Preserve optional audio using a codec supported by the output container.
- Validate the actual output with ffprobe and keep P2 changes separate from P1 and S2.

## Agent workflow

1. Read this file and the relevant code. Check what already exists before adding anything.
2. Map the task to the requirements above and state a short plan.
3. Change only what the task needs. Keep existing functionality and user work.
4. Run the relevant tests and fix errors you introduced.
5. Verify media output itself (`ffprobe`, or view the frames). A zero exit code is not enough, especially for Ex 7.
6. Add the prompt, actions, commands and verification results to `PROMPTS.md`.

## Rules

- Do not commit or push without permission.
- Ask before adding a dependency.
- Do not invent requirements. Report ambiguous ones.
- Never invent logs, results or timings, or claim something works without checking it.

## Final report

List the requirements completed and not completed, files created or modified, tests run with results (including skips), and known limitations.