"""HTTP service that transcodes videos for the P2 API."""

import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from transcode import (
    TranscodeError,
    TranscodeTimeout,
    profile_for,
    transcode_hls_ladder,
    transcode_ladder,
    transcode_video,
)


class Handler(BaseHTTPRequestHandler):
    def respond(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        if self.path == "/health":
            self.respond(200, b'{"status":"ok"}', "application/json")
        else:
            self.respond(404, b"Not found", "text/plain")

    def do_POST(self) -> None:
        url = urlparse(self.path)
        if url.path not in {"/convert", "/ladder", "/ladder/hls"}:
            self.respond(404, b"Not found", "text/plain")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                raise ValueError("Provide a video body")
            video = self.rfile.read(length)
            if len(video) != length:
                raise ValueError("Incomplete video body")
            if url.path == "/convert":
                params = parse_qs(url.query, keep_blank_values=True)
                codec_values = params.get("codec", [])
                if len(codec_values) != 1:
                    raise ValueError("Provide one codec")
                height_values = params.get("height", [])
                if len(height_values) > 1:
                    raise ValueError("Provide one output height")
                try:
                    height = int(height_values[0]) if height_values else None
                except ValueError as exc:
                    raise ValueError("Invalid output height") from exc
                profile = profile_for(codec_values[0])
                result = transcode_video(video, codec_values[0], height)
                content_type = profile.media_type
            elif url.path == "/ladder":
                result = transcode_ladder(video)
                content_type = "application/zip"
            else:
                result = transcode_hls_ladder(video)
                content_type = "application/zip"
        except ValueError as exc:
            self.respond(400, str(exc).encode("utf-8"), "text/plain")
            return
        except TranscodeTimeout:
            self.respond(504, b"Video conversion timed out", "text/plain")
            return
        except TranscodeError:
            self.respond(500, b"FFmpeg could not convert the video", "text/plain")
            return
        except subprocess.SubprocessError:
            self.respond(500, b"FFmpeg conversion failed", "text/plain")
            return
        self.respond(200, result, content_type)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8001), Handler).serve_forever()
