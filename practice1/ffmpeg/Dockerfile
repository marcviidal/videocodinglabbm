
# Small Debian image
FROM debian:bookworm-slim

# Install FFmpeg and Python for the HTTP service.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /service
COPY server.py battle.py video.py ./
EXPOSE 8001
CMD ["python3", "server.py"]
