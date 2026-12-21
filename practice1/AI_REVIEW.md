# Docker image size and build cache review

## Measurements

Sizes are the values reported by `docker images` before and after rebuilding the API image.

| Image | Before | After | Change |
|---|---:|---:|---:|
| `practice1-api` | 948 MB | 563 MB | −385 MB (about 41%) |
| `practice1-ffmpeg` | 809 MB | 809 MB | No change |

The rest of reviews were not done since the chosen AI doesn't have the permits to check security compromises.

## Suggestions

| Suggestion | Decision | Reason |
|---|---|---|
| Remove `opencv-python` from the API requirements | Accepted | No code in `practice1` imports OpenCV. Pillow, NumPy and SciPy cover the current image operations. |
| Copy only the application, services, tests and pytest configuration | Accepted | The API image no longer includes unrelated project files. |
| Exclude pytest caches and coverage output from the build context | Accepted | Generated files do not need to be sent to the build. |
| Install FFmpeg in the API image as well | Rejected | The separate FFmpeg service already performs resize and battle, so a second installation would add size. |
| Remove test dependencies from the API image | Rejected | The exercise requires `docker compose run api pytest` to work. |

## Verification

The measurements used `docker images` for both image tags. After `docker compose build api`, `docker compose run --rm api pytest` reported 27 passed tests and one deprecation warning.

A second `docker compose build api` reported `CACHED` for the requirements copy and installation steps.
