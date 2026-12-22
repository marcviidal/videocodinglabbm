# S2 · MPEG-4 Lab — agent log

The shared request was to follow [AI_CONTEXT.md](../../AI_CONTEXT.md) and
implement the attached S2 lab. Descriptions summarize the slides. Logs record
the work performed in this session. The broader conversation is recorded in
[the P1 prompt log](../PROMPTS.md).

## Exercise 1 — Project context

**Description** — Document architecture, conventions, FFmpeg calls and
testing. Compare the same task with and without context.

**Agent log** — Inspected the repository, API, FFmpeg client and tests.
Read the context file before extending the project.

**Comparison:**

**Without context file:** The agent analysed the repository independently, identifying its architecture, code structure, dependencies and development conventions. It implemented the assignment based on its own interpretation of the existing project, which resulted in some potential misunderstandings, unnecessary changes or inconsistencies.

**With context file:** The agent used the predefined project documentation to understand the architecture, components, technologies and development conventions. This allowed it to make more informed implementation decisions, preserve the existing architecture and complete the assignment with fewer unnecessary modifications.

## Exercise 2 — Resolution

**Description** — Create an FFmpeg endpoint to change BBB resolution.

**Agent log** — Added the API route and FFmpeg scale operation. Tested
with a generated clip, then collected the resized BBB output through Compose.

## Exercise 3 — Chroma subsampling

**Description** — Change video chroma sampling and compare 4:4:4,
4:2:2 and 4:2:0 file sizes.

**Agent log** — Added pixel-format options for all three modes. The first
BBB request failed on its odd width. Added consistent even-size padding,
rebuilt the worker and measured the returned MP4 sizes.

**Size comparison** — BBB MP4 outputs, including audio and container overhead.

| Sampling | Size (bytes) |
| --- | ---: |
| 4:4:4 | 2,919,591 |
| 4:2:2 | 3,270,172 |
| 4:2:0 | 3,041,535 |

## Exercise 4 — Video info

**Description** — Return at least five relevant video properties using
ffprobe JSON.

**Agent log** — Added the ffprobe format and stream route. Remuxed the
provided MOV clip to MP4 and saved the response.

## Exercise 5 — BBB container

**Description** — Package 20 seconds of video with AAC mono, MP3 stereo
at a lower bitrate and AC3 audio.

**Agent log** — Added the four-stream FFmpeg command. The first BBB
output included a timecode data track. Added -write_tmcd 0, rebuilt
the worker and checked the final probe response.

## Exercise 6 — Track counter

**Description** — Count tracks and report each type and codec using the
exercise 5 MP4.

**Agent log** — Added the stream counter. Submitted the exercise 5
output to the API and verified the four-track response.

## Exercise 7 — Macroblocks and motion vectors

**Description** — Output a video showing macroblocks and motion vectors.
Record the first command and what needed correction.

**Agent log** — The first command used -flags2 +export_mvs and
-vf codecview=mv=pf+bf+bb:block=1. The BBB output lacked visible block
boundaries.

Initial error —  -export_side_data +venc_params missing to show the grid.

**Agent log** — Added -export_side_data +venc_params before the input,
rebuilt and inspected a P-frame showing the grid and arrows.

## Exercise 8 — YUV histogram

**Description** — Generate a video displaying the YUV histogram.

**Agent log** — Added the stacked histogram filter, generated the BBB
video through Compose and extracted the screenshot at 12 seconds.

## Exercise 9 — GOP explorer

**Description** — Return frame types and sizes. Compare different -g
and -bf settings.


**Agent log** — Added the GOP encoder and ffprobe frame reader. Encoded
both settings, saved frame JSON and counted frame types. Left the
student-written paragraph pending.

**Explanation:** The results show that changing the encoding settings has a significant effect on the distribution of I, P and B frames. With -g 12 -bf 0, there are 41 I-frames, 440 P-frames and no B-frames. However, with -g 48 -bf 3, the number of I-frames decreases to 11, the number of P-frames decreases to 146, and 324 B-frames appear. The -g parameter controls the maximum distance between I-frames: a smaller value creates I-frames more frequently, while a larger value reduces their frequency. The -bf parameter controls the maximum number of consecutive B-frames, so setting it to 0 disables them, while setting it to 3 allows them. In terms of frame sizes, I-frames are generally the largest because they contain complete image information, P-frames are smaller because they use previous frames as references, and B-frames are usually the smallest because they can use both previous and future frames for prediction. Overall, using more B-frames and fewer I-frames improves compression and reduces the file size, but it can increase encoding complexity and decoding requirements.

## Exercise 10 — Prompt battle

**Description** — Generate an endpoint with two AIs and compare
functionality, lines of code, passing tests and repair time.

**Agent log** — Local pytest reported 43 passed and 2 skipped.
Compose pytest reported 36 passed and 9 skipped. All video routes
were exercised with BBB through Compose.
