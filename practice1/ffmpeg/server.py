"""Small HTTP service that resizes images with FFmpeg."""

import json
import math
import subprocess
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from battle import compare
from video import process_video


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, b'{"status":"ok"}', "application/json")
        else:
            self.respond(404, b"Not found", "text/plain")

    def do_POST(self):
        url = urlparse(self.path)
        if url.path.startswith("/video/"):
            self.video(url)
            return
        if url.path == "/battle":
            self.battle(url)
            return
        if url.path != "/resize":
            self.respond(404, b"Not found", "text/plain")
            return

        try:
            factor = float(parse_qs(url.query)["factor"][0])
            length = int(self.headers["Content-Length"])
            if not math.isfinite(factor) or not 0 < factor <= 16 or length <= 0:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            self.respond(400, b"Invalid factor or image body", "text/plain")
            return

        image = self.rfile.read(length)
        scale = (
            f"scale=w='max(1,round(iw/{factor}))':"
            f"h='max(1,round(ih/{factor}))'"
        )
        try:
            result = subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-i", "pipe:0", "-vf", scale,
                    "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png",
                    "pipe:1",
                ],
                input=image,
                capture_output=True,
                check=True,
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            self.respond(504, b"FFmpeg timed out", "text/plain")
            return
        except subprocess.CalledProcessError:
            self.respond(400, b"FFmpeg could not process the image", "text/plain")
            return

        self.respond(200, result.stdout, "image/png")

    def video(self, url):
        try:
            length = int(self.headers["Content-Length"])
            if length <= 0:
                raise ValueError("Empty video")
            params = {k: v[0] for k, v in parse_qs(url.query).items()}
            result = process_video(self.rfile.read(length), url.path[7:], params)
            if isinstance(result, dict):
                self.respond(200, json.dumps(result).encode(), "application/json")
            else:
                self.respond(200, result, "video/mp4")
        except (ValueError, KeyError, TypeError, subprocess.CalledProcessError):
            self.respond(400, b"Invalid video or parameters", "text/plain")
        except subprocess.TimeoutExpired:
            self.respond(504, b"Video processing timed out", "text/plain")
        except OSError:
            self.respond(500, b"Video processing failed", "text/plain")

    def battle(self, url):
        try:
            target = int(parse_qs(url.query)["target_bytes"][0])
            length = int(self.headers["Content-Length"])
            if target < 1 or length < 1:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            self.respond(400, b"Invalid target or image body", "text/plain")
            return

        try:
            result = compare(self.rfile.read(length), target)
            content = json.dumps(result, allow_nan=False).encode("utf-8")
        except (subprocess.SubprocessError, OSError, ValueError):
            self.respond(500, b"FFmpeg could not compare the codecs", "text/plain")
            return
        self.respond(200, content, "application/json")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8001), Handler).serve_forever()
