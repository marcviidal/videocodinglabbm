# P2 Exercise 2 - Equal-target-bitrate codec benchmark

## Setup

- **Input:** [20-second BBB clip](<data/Big_Buck_Bunny_1080_20s_20MB.mp4>), H.264, 1920x1080, 60 fps, video only.
- **Rate-control target:** `-b:v 4M` for every encoder; audio disabled with `-an`.
- **Pixel format:** `yuv420p`; input dimensions and frame rate preserved.
- **Tools:** FFmpeg 9.0.2 full build on Windows, with the `libvmaf` filter.
- **Encode time:** wall-clock time around each FFmpeg process.
- **VMAF:** mean score over 1,200 matched frames, comparing each encode with the supplied H.264 clip.

The reference is the supplied compressed H.264 clip, not a lossless master. All encodes used the same target, but their measured average video bitrates differ; results are therefore not a strict equal-*actual*-bitrate comparison.

## Results

| Codec | Encode time | File size | Actual average video bitrate | Mean VMAF | Encoded output |
|---|---:|---:|---:|---:|---|
| VP8 | 15.02 s | 10.66 MB (10,659,313 B) | 4,260 kb/s | 74.84 | [WebM](<data/benchmark/BBB-20s-vp8-4Mbps.webm>) |
| VP9 | 114.43 s | 12.76 MB (12,761,056 B) | 5,101 kb/s | 89.53 | [WebM](<data/benchmark/BBB-20s-vp9-4Mbps.webm>) |
| H.265 | 23.73 s | 9.84 MB (9,839,192 B) | 3,928 kb/s | 89.11 | [MP4](<data/benchmark/BBB-20s-h265-4Mbps.mp4>) |
| AV1 | 129.96 s | 10.98 MB (10,977,220 B) | 4,389 kb/s | 92.87 | [MP4](<data/benchmark/BBB-20s-av1-4Mbps.mp4>) |

![Bar charts comparing encode time, file size, VMAF, and actual average bitrate](<P2 Exercise2 - Codec Benchmark.svg>)

## Encoder settings

| Codec | Encoder settings (in addition to the shared target) |
|---|---|
| VP8 | `libvpx`, `-deadline good -cpu-used 4` |
| VP9 | `libvpx-vp9`, `-deadline good -cpu-used 4` |
| H.265 | `libx265`, `-preset medium -tag:v hvc1` |
| AV1 | `libaom-av1`, `-cpu-used 6 -tag:v av01` |

## ANALYSIS

AV1 had the highest VMAF score, but took the longest to encode. H.265 was much faster and produced the smallest file, with a VMAF score close to VP9's, i think this is beacause the original file was already in H.264. 
VP8 encoded fastest, but had the lowest VMAF score.
VP9 exceeded the 4 Mbps target by the largest amount. sets a shared encoder target; it does not guarantee identical measured average bitrate in this one-pass test.
We can say that AV1 compresses best but encoding time explodes without hardware support; it pays off for content encoded once and watched many times (VOD at scale), not for live or low-volume content.

