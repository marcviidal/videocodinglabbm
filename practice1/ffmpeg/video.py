"""Video operations used by the MPEG-4 lab service."""

import json
import subprocess
import tempfile
from pathlib import Path


def run_tool(args):
    """Run a media tool and return its stdout."""
    return subprocess.run(
        args, capture_output=True, check=True, timeout=300
    ).stdout


def probe(path, *options):
    return json.loads(run_tool([
        "ffprobe", "-v", "error", *options, "-of", "json", str(path)
    ]))


def process_video(data, operation, params):
    """Process one uploaded video in an isolated temporary directory."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "input.mp4"
        output = root / "output.mp4"
        source.write_bytes(data)
        if operation == "info":
            return probe(source, "-show_format", "-show_streams")
        if operation == "tracks":
            streams = probe(source, "-show_streams").get("streams", [])
            return {
                "count": len(streams),
                "tracks": [
                    {"index": s["index"], "type": s.get("codec_type"),
                     "codec": s.get("codec_name")} for s in streams
                ],
            }
        if operation == "gop":
            frames = probe(source, "-select_streams", "v:0", "-show_frames",
                           "-show_entries", "frame=pict_type,pkt_size,pts_time")
            return {"frames": [
                {"type": f.get("pict_type"),
                 "size_bytes": int(f["pkt_size"]) if "pkt_size" in f else None,
                 "timestamp": float(f["pts_time"]) if "pts_time" in f else None}
                for f in frames.get("frames", [])
            ]}

        args = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(source)]
        if operation == "resolution":
            width, height = int(params["width"]), int(params["height"])
            if not (2 <= width <= 4096 and 2 <= height <= 4096
                    and width % 2 == height % 2 == 0):
                raise ValueError("Use even dimensions between 2 and 4096")
            args += ["-vf", f"scale={width}:{height}", "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-c:a", "aac"]
        elif operation == "chroma":
            sampling = params["sampling"]
            formats = {"444": "yuv444p", "422": "yuv422p", "420": "yuv420p"}
            # H.264 subsampled formats need even dimensions. Pad all modes
            # consistently so their file sizes are comparable.
            args += ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                     "-c:v", "libx264", "-pix_fmt", formats[sampling],
                     "-c:a", "aac"]
        elif operation == "container":
            # Encode three versions of the first audio stream alongside the video.
            args += ["-t", "20", "-map", "0:v:0", "-map", "0:a:0",
                     "-map", "0:a:0", "-map", "0:a:0",
                     "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-c:a:0", "aac", "-ac:a:0", "1",
                     "-c:a:1", "libmp3lame", "-ac:a:1", "2", "-b:a:1", "64k",
                     "-c:a:2", "ac3", "-b:a:2", "192k"]
        elif operation == "motion":
            args = ["ffmpeg", "-v", "error", "-nostdin", "-y",
                    "-flags2", "+export_mvs", "-export_side_data", "+venc_params",
                    "-i", str(source),
                    "-vf", "codecview=mv=pf+bf+bb:block=1,pad=ceil(iw/2)*2:ceil(ih/2)*2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]
        elif operation == "histogram":
            args += ["-vf", "format=yuv444p,histogram=display_mode=stack:levels_mode=linear",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]
        elif operation == "encode-gop":
            g, bf = int(params["g"]), int(params["bf"])
            if not (1 <= g <= 1000 and 0 <= bf <= 16):
                raise ValueError("Invalid GOP settings")
            args += ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                     "-c:v", "libx264", "-g", str(g), "-bf", str(bf),
                     "-sc_threshold", "0", "-pix_fmt", "yuv420p", "-c:a", "aac"]
        else:
            raise ValueError("Unknown video operation")
        # MOV inputs can carry timecode metadata that creates an extra data
        # track in MP4. Disable it so the lab container has four tracks.
        run_tool(args + ["-write_tmcd", "0", "-movflags", "+faststart", str(output)])
        return output.read_bytes()
