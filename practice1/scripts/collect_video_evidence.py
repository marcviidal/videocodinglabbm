"""Collect lab results from a local video through the running API.

Usage: python scripts/collect_video_evidence.py data/bbb_source.mp4
"""

import argparse
import json
import subprocess
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--output", type=Path, default=Path("data/evidence"))
    parser.add_argument("--frame-time", type=float, default=0,
                        help="Histogram screenshot time in seconds")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = args.video.read_bytes()

    def request(operation, params=None, data=None):
        boundary = uuid4().hex
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="input.mp4"\r\n'
            "Content-Type: video/mp4\r\n\r\n"
        ).encode() + (source if data is None else data) + f"\r\n--{boundary}--\r\n".encode()
        url = f"{args.url}/video/{operation}?{urlencode(params or {})}"
        req = Request(
            url, data=body, method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with urlopen(req, timeout=330) as response:
            return response.read()

    def save_json(name, value):
        (args.output / f"{name}.json").write_text(
            json.dumps(value, indent=2), encoding="utf-8"
        )

    save_json("info", json.loads(request("info")))
    sizes = {}
    for sampling in ("444", "422", "420"):
        video = request("chroma", {"sampling": sampling})
        sizes[sampling] = len(video)
    save_json("chroma_sizes_bytes", sizes)
    (args.output / "resized.mp4").write_bytes(
        request("resolution", {"width": 640, "height": 360})
    )
    container = request("container")
    (args.output / "bbb_20s.mp4").write_bytes(container)
    save_json("ex_5_container_probe", json.loads(request("info", data=container)))
    save_json("ex_6_tracks", json.loads(request("tracks", data=container)))
    (args.output / "ex_7_motion.mp4").write_bytes(request("motion"))
    histogram = args.output / "ex_8_histogram.mp4"
    histogram.write_bytes(request("histogram"))
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", str(args.frame_time), "-i", str(histogram),
        "-frames:v", "1", str(args.output / "ex_8_histogram.png"),
    ], check=True)
    for g, bf in ((12, 0), (48, 3)):
        encoded = request("encode-gop", {"g": g, "bf": bf})
        save_json(f"ex_9_gop_{g}_{bf}", json.loads(request("gop", data=encoded)))


if __name__ == "__main__":
    main()
