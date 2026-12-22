# AI context

## Architecture

- `first_seminar/first_seminar.py` is the standalone seminar exercise script. Its sibling directories hold source images and generated examples.
- `practice1/` contains the JPEG as a Service application. `app/main.py` defines FastAPI routes for the P1 image operations and the S2 video routes. `services/` contains reusable color conversion, 8×8 codec, zigzag, RLE, DWT, PSNR and resize helpers.
- `services/ffmpeg_client.py` calls the separate HTTP service in `ffmpeg/server.py`. `ffmpeg/battle.py` uses FFmpeg to compare JPEG and JPEG2000 sizes and metrics. The API handles color conversion, chroma and mini-JPEG locally.
- `practice1/s2/` groups S2-specific documentation, prompts, evidence, the evidence-collection script, video tests, and an isolated histogram candidate. The running video routes are integrated with the shared P1 API and FFmpeg service in `practice1/app/main.py`, `practice1/services/ffmpeg_client.py`, and `practice1/ffmpeg/`.
- `compose.yaml` starts the API on port 8000 and the FFmpeg service on port 8001 within the Compose network. The API depends on the FFmpeg health check.

## Conventions

- Keep route handling in `app/main.py` and reusable image operations in `services/`. Add P1 tests under `practice1/tests/` and S2 video tests under `practice1/s2/tests/`.
- Use NumPy arrays for numerical operations and Pillow for image loading and encoding. Uploaded images are oriented with EXIF transpose before processing.
- Preserve the existing API field names, response formats and parameter bounds. Resize returns PNG, chroma returns JPEG, and mini-JPEG and battle return JSON. A null PSNR denotes a lossless reconstruction.
- Python dependencies are pinned where specified in `practice1/requirements.txt`. Keep generated caches and large media out of Git as described in `.gitignore`.

## Calling FFmpeg

- Use `resize_with_ffmpeg(image_bytes, factor)` or `battle_with_ffmpeg(image_bytes, target_bytes)` from `services.ffmpeg_client`. The client posts PNG bytes to `/resize` or `/battle`, using `FFMPEG_URL` or the default `http://ffmpeg:8001`.
- The API runs these blocking calls in a thread pool and maps `FFmpegError` to HTTP 502. Resize divides each dimension by the factor. Battle reports the actual encoded sizes closest to the target found by its search.
- The FFmpeg container invokes `ffmpeg` with subprocess argument lists. Resize streams through stdin and stdout. Battle uses a temporary directory per request and reads PSNR and SSIM from FFmpeg output. S2 video processing also runs in this shared FFmpeg service.
- `services/resize.py` also provides a direct file-based FFmpeg helper used by its unit test. This requires an FFmpeg executable on PATH.

## Run and test

From the repository root, enter `practice1` first.

```powershell
cd practice1
docker compose up --build -d
docker compose run --rm api pytest
docker compose run --rm api pytest --cov=app --cov=services --cov-report=term-missing
docker compose down
```

Swagger is available at [http://localhost:8000/docs](http://localhost:8000/docs) while the services are running. See `practice1/README.md` for request examples.

For local testing, install `requirements.txt` in a Python environment and run `python -m pytest` from `practice1`. The direct resize test needs FFmpeg on PATH. API unit tests use `TestClient` and monkeypatch the FFmpeg client calls. Container integration tests run when `FFMPEG_URL` is set and the service is reachable. Without that variable they are skipped. Compose supplies it to the API container.


# Programming Practice Agent

## Objective
Implement the programming assignment described in
the PowerPoint specification.

## Instructions

1. Read all assignment documentation before modifying code.
2. Extract every functional and technical requirement.
3. Analyse the existing repository structure.
4. Identify missing or incorrect functionality.
5. Create an implementation plan.
6. Implement only changes required by the assignment.
7. Preserve existing architecture and coding conventions.
8. Do not remove existing functionality unless required.
9. Do not invent requirements that are not in the specification.
10. Run relevant tests after implementation.
11. Fix errors introduced by your changes.
12. Never claim a requirement is completed without
    verifying it.

## Workflow

Phase 1: Analyse the PowerPoint.
Phase 2: Create a requirements checklist.
Phase 3: Analyse the repository.
Phase 4: Map requirements to existing code.
Phase 5: Implement missing functionality.
Phase 6: Execute tests and validations.
Phase 7: Generate a compliance report.

## Restrictions

- Do not overwrite existing user work.
- Do not commit or push without permission.
- Ask before introducing new dependencies.
- Report any ambiguous requirements.

## Final report

Include:
- Requirements completed.
- Files created or modified.
- Tests executed and results.
- Requirements not completed.
- Known limitations.
