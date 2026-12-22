# JPEG as a Service

This project exposes the S1 image processing exercises through a FastAPI API. It converts RGB pixels to YUV, resizes images, applies JPEG chroma subsampling, runs the mini-JPEG encoder, and compares JPEG with JPEG2000 using PSNR and SSIM.

## Architecture

```mermaid
flowchart LR
    Client[Client / Swagger / curl] -->|HTTP| API[FastAPI container]
    API --> Local[Python services / Pillow]
    Local -->|Color, chroma, mini-JPEG results| API
    API -->|Image and parameters| FF[FFmpeg HTTP service container]
    FF -->|Resized PNG or battle metrics| API
    API -->|JSON or image| Client
```

The API handles color conversion, chroma and mini-JPEG locally. For resize and battle, it sends the image to the FFmpeg service over the Compose network. Battle uses a separate temporary directory per request and removes it when processing finishes.

## Run

Install and start Docker Desktop or Docker Engine with Docker Compose. From the repository root, enter the project directory and start both services.

```powershell
cd practice1
docker compose up --build -d
```

Open [Swagger](http://localhost:8000/docs) to try the endpoints. To stop the services, run `docker compose down` from `practice1`.

## curl examples

Run these examples from `practice1`. They use the included `croissant_444.png` image. On Windows, `curl.exe` calls the curl executable from PowerShell.

```powershell
# Health
curl.exe http://localhost:8000/health

# RGB to YUV
'{"rgb":[255,0,0]}' | curl.exe -X POST http://localhost:8000/color/rgb-to-yuv -H "Content-Type: application/json" --data-binary "@-"

# Resize to half the width and height
curl.exe -X POST "http://localhost:8000/image/resize?factor=2" -F "file=@croissant_444.png" -o resized.png

# Chroma subsampling, choose 4:4:4, 4:2:2 or 4:2:0
curl.exe -X POST http://localhost:8000/image/chroma -F "file=@croissant_444.png" -F "subsampling=4:2:0" -o chroma.jpg

# Mini-JPEG, quality from 1 to 100
curl.exe -X POST "http://localhost:8000/jpeg/encode?quality=50" -F "file=@croissant_444.png"

# JPEG versus JPEG2000, target size in bytes
curl.exe -X POST http://localhost:8000/battle -F "file=@croissant_444.png" -F "target_bytes=25000"
```

Resize returns PNG and chroma returns JPEG. Mini-JPEG reports the size of its compact JSON RLE payload and the grayscale PSNR. Battle compares grayscale encodings and reports each actual size, PSNR and SSIM. Encoded sizes may differ from the target. A `null` PSNR denotes a lossless reconstruction.

## Tests

```powershell
docker compose run api pytest
docker compose run api pytest --cov=app --cov=services --cov-report=term-missing
```

The tests use FastAPI's `TestClient` and exercise the FFmpeg service when Compose supplies `FFMPEG_URL`.

## S2 video lab

S2-specific lab notes, prompts, evidence, the evidence-collection script,
video tests, and an isolated histogram candidate are grouped under
[`s2/`](s2/). Start Compose from this directory as usual; the S2 routes are
integrated into the same API and FFmpeg service as the P1 image routes. The
route and worker integration remains in `app/main.py`,
`services/ffmpeg_client.py`, and `ffmpeg/`. See
[`s2/S2_LAB.md`](s2/S2_LAB.md) for the video endpoints and evidence workflow.
