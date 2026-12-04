# Archive decisions

Why finished work is stored the way it is.

## Why it works this way

- **Cold storage is a folder copy.** `archive <edit> <folder>` copies the raw clips, the kept render
  and the edit into `<folder>/<edit name>/`. A Google Drive for desktop folder syncs it with no
  API or login.
- **Every copy is verified** (sha256, in `manifest.json`). Identical files are skipped; a different
  file under the same name stops the run.
- **The folder must already exist**, so a typo can't write somewhere local by mistake.
- **Finishing happens only when a user asks, in order:** `clean` (choose the version), then
  `archive`, then deleting raw clips, and only after the archive succeeded. A user's Drive path is
  never committed.

## Mistakes not to repeat

- None recorded yet.

## Log

Compacted on 2026-12-04 from 1 file (cold archive); `git log -- decisions/` has the original. New
decisions go below, oldest first, using the template in [README.md](README.md).
