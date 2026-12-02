# one folder per video

- **Date:** 2026-12-02
- **Requested by:** project owner
- **Area:** process

## Feedback

Create outputs under a different folder for each video; we are getting a lot of versions.
Approach each video that we will share as a project.

## Decision

- A video we share is a **project**: its edits live in `edits/<project>/` and render to
  `out/<project>/<name>-v<n>.mp4`. Try-out variants of the same video (the ginga mocks, the
  armada fail hooks) share their project, so all versions of one video sit side by side.
- `tests/test_edits.py` enforces it: no edit at the top of `edits/`, and each edit's output is
  `out/<project>/<edit name>.mp4`. Nothing in the code changed: `render` already creates the
  folder and versions are counted per output path.
- Existing edits moved into `talent-practice`, `five-steps`, `ginga`, `martelo-de-chao` and
  `armada`, and their renders moved with them, so version numbering continues.
