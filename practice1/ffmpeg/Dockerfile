
# Small Debian image
FROM debian:bookworm-slim

# Install only FFmpeg, then clean the apt cache to keep the image small
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Folder where the API and this container will share files later (exercise 5)
WORKDIR /data