FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /service
COPY server.py transcode.py ./

EXPOSE 8001

CMD ["python3", "server.py"]
