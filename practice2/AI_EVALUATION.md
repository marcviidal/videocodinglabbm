# AI Evaluation

Where it helped

For [PR #2](https://github.com/marcviidal/videocodinglabbm/pull/2), the AI
implemented optional output-height scaling, added tests and documentation, and
responded to an independent review that found no significant issues. The
change was merged after the test suite passed.

Where it could have done better

The AI sidetracked a lot instead of focusing on the requested deliverable.
During the issue-to-PR task, I had to ask several times what was happening,
where it was running, and for progress. The first coding-agent attempt was
cancelled, and the AI could have switched to direct implementation sooner.
It also gave more explanation than needed after I asked for short answers.

There was a concrete bug in the height implementation: the first API test for
`height=720` unexpectedly returned HTTP 422. The AI changed the query
validation and reran the tests; all 26 then passed. This took one correction
after the initial implementation. The failure and regression test are in
[`test_api.py`](./tests/test_api.py).

The AI should have checked the full checklist earlier, kept updates brief, and
verified each deliverable before calling it complete. Time spent fixing the
bug was not recorded. I cannot identify a clear intentional lie, but the AI
did lose focus and needed repeated reminders to stay on task.

## Code reduction measurements

The measurements cover Python files in `app`, `services`, `ffmpeg`, and
`tests`. Tests were run locally with Python 3.14.

| Metric | Before | After |
| --- | ---: | ---: |
| Python code lines (cloc) | 802 | 797 |
| Test coverage | 62% | 63% |
| Average Radon complexity | 3.76 | 3.62 |
| `transcode_hls_ladder` complexity | 14 | 11 |

The refactored version passed all 26 tests. Coverage includes the FFmpeg
worker server, which is not directly exercised by the current tests.
