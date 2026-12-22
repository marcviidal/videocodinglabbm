# S2 · MPEG-4 Lab

The existing image API remains available. The new routes accept a multipart
`file` upload and forward the video to the FFmpeg worker. Run
`docker compose up --build -d` from `practice1` and open
[Swagger](http://localhost:8000/docs).

## Endpoints

| Exercise | Route | Parameters and result |
| --- | --- | --- |
| 2 | POST `/video/resolution` | Query `width=640&height=360`; MP4 |
| 3 | POST `/video/chroma` | Query `sampling=444`, `422` or `420`; H.264 MP4 |
| 4 | POST `/video/info` | ffprobe format and stream JSON |
| 5 | POST `/video/container` | First 20 seconds, one video and AAC mono, MP3 stereo and AC3 audio streams |
| 6 | POST `/video/tracks` | Stream count, type and codec |
| 7 | POST `/video/motion` | MP4 using decoder motion-vector export and codecview |
| 8 | POST `/video/histogram` | MP4 with stacked YUV histograms |
| 9 | POST `/video/gop` | Frame type, packet size in bytes and timestamp |
| 9 | POST `/video/encode-gop` | Query `g=12&bf=2`; H.264 MP4 for comparison |

Example from PowerShell

```powershell
curl.exe -X POST "http://localhost:8000/video/resolution?width=640&height=360" -F "file=@data/bbb_source.mp4" -o data/resized.mp4
curl.exe -X POST "http://localhost:8000/video/info" -F "file=@data/bbb_source.mp4"
```

Use [the Blender download page](https://peach.blender.org/download/) for
Big Buck Bunny. Keep videos in `data/`, which Git ignores. The container
operation requires an audio stream and cuts at 20 seconds when the input is
long enough.

## Evidence

With the API running and FFmpeg on the host PATH, collect all results using

```powershell
python scripts/collect_video_evidence.py data/bbb_source.mp4 --frame-time 12
```

Results, including videos, ffprobe JSON, histogram screenshot and GOP
sequences, are written to `data/evidence/`. The script uses the container
output as input for the track counter. Copy only small JSON and screenshots
into the submission. Attribute Big Buck Bunny to the Blender Foundation
when sharing its imagery.

The checked-in `evidence/bbb/` results use the first 20 seconds of
Big Buck Bunny, © 2008 Blender Foundation, licensed CC BY 3.0.
The source was `big_buck_bunny_480p_h264.mov.zip`. The clip was remuxed
to MP4 with FFmpeg using `-t 20 -map 0:v:0 -map 0:a:0 -c copy`.
The original is 853 × 480. Encoded outputs are padded to even dimensions
where needed. Synthetic results remain in `evidence/synthetic/`.

| Sampling | Synthetic output bytes |
| --- | ---: |
| 4:4:4 | 2919591 |
| 4:2:2 | 3270172 |
| 4:2:0 | 3041535 |

The values include audio and MP4 overhead. Encoded sizes depend on content
and encoder settings.

The BBB GOP results contain 41 I and 440 P frames for `g=12,bf=0`,
and 11 I, 146 P and 324 B frames for `g=48,bf=3`. The JSON files
preserve the individual frame sizes. The student must write the exercise 9
explanation without AI, as required by the slides.

The first motion command used `-flags2 +export_mvs` with
`-vf codecview=mv=pf+bf+bb:block=1`. The BBB output lacked visible block
boundaries. Adding `-export_side_data +venc_params` before the input made
the grid visible. A P-frame was inspected and shows the grid and arrows.
See `evidence/bbb/ex_7_motion_frame.png`. FFprobe also reported motion-vector
side data in the source.

The final MP4 contains four tracks, as shown in `evidence/bbb/ex_6_tracks.json`
and `ex_5_container_probe.json`. Disabling timecode writing removed an extra
data track inherited from the MOV input. Videos are local in
`data/bbb_evidence/`. The histogram screenshot is `evidence/bbb/ex_8_histogram.png`.

## Verification and remaining work

```powershell
python -m pytest -q
docker compose run --rm api pytest -q
```

Local tests exercise FFmpeg operations on a generated clip when FFmpeg is
available. Compose tests skip those local worker tests because the API image
does not contain FFmpeg. The evidence script also exercised all video routes
through the running Compose API.

Exercise 1 still needs a controlled comparison of the same task in separate
agent sessions with and without the context file. Exercise 10 requires a
second AI and a measured comparison of results, lines, passing tests and
repair time. No second AI result or timing was collected here. The student's
exercise 9 paragraph remains outstanding.
