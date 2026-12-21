## Exercici 4: quatre endpoints

**Prompt:** continuem implementant els quatre endpoints: conversió RGB→YUV, resize d'imatge, subsampling de croma 4:4:4/4:2:2/4:2:0 i mini-JPEG amb mida i PSNR.

## Exercici 5: Docker Compose

**Prompt:** «Set up a Docker Compose project with two containers: one running a FastAPI application and the other running FFmpeg. Make sure both containers can communicate so that the API can send images and resize factors to the FFmpeg container, which processes the images and returns the resized results, use a tiny HTTP server in the FFmpeg container.»

## Exercici 6: JPEG i JPEG2000

**Prompt:** Use exercise 9 in `first_seminar/first_seminar.py` to implement `POST /battle` with FastAPI and the existing FFmpeg service. Accept an image and `target_bytes`, compare grayscale JPEG and JPEG2000 near that size, and return each codec's actual size, PSNR, and SSIM. Check it with `practice1/croissant_444.png` at 25000 bytes.

## Exercici 7: tests

**Prompt:** Generate FastAPI TestClient tests for every endpoint. Make them run inside Docker with `docker compose run api pytest`.

## Exercici 8: README i arquitectura

**Prompt:** next generate a Mermaid architecture diagram from the code and create a README: what it does, how to run it, curl examples for each endpoint.

## Exercici 9: AI review: your infrastructure

**Prompt:** Act as if you don't kow the project only for this prompt: make a review: image size, running as root, layer caching, secrets… 

# Exercise 10 — AI limitations

**Prompt:** find ways to break the API: huge files, corrupt images, ../../etc/passwd as a file name, 100 requests at once

