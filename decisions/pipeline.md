# Pipeline decisions

Why clips become renders, and pages show them, the way they do.

## Why it works this way

- **One timeline of clips.** An edit lists `clips` (cut, slow, rotate, scale, join) instead of one
  input, so every video is cut and graded the same way.
- **Renders are versions.** `<name>-v<n>.mp4`, one above the highest, never overwritten. Renders are
  deterministic, so a render identical to the latest is not stored again ("unchanged"). `clean`
  keeps one version and runs only when a user asks. GPS is always stripped.
- **Python stays.** ~65% of render time is ffmpeg decoding 4K HEVC, which Rust wouldn't change.
  Profile first; the one Python hotspot (re-scaling the whole layer per pop) was fixed by
  transforming only the area around the text. Hardware decoding was not taken: its output can
  differ between machines.
- **Review previews.** The review page plays a small H.264 copy of each clip (480 px, keyframe
  every 0.5 s, same timeline), made once in the previews folder. Edits and renders use the originals.
- **Pages change only what an action changed.** Keep, Reject, label and lesson changes rebuild one
  card. Saves go out one at a time and files are written whole, so a read never sees half a file.

## Mistakes not to repeat

- Firefox doesn't play HEVC, and a page of 4K players is heavy anywhere: hence the previews.
- Removed videos kept their downloads open until every connection was taken and new videos stayed
  black: a removed video drops its source, and video responses are small (512 KB).
- A second click on Keep silently un-kept 14 takes: pressed buttons read "✓ Kept · undo".
- Reloading the whole page after every action lost the user's place.
- Finding fun camera moments by motion (upper vs lower body): a finger wag measured like walking
  back. Claude reads them on a `sheet` (one frame per second, timestamped) instead.

## Log

Compacted on 2026-12-04 from 2 files (versioned renders, review previews and fixes) and the
pipeline half of v7; `git log -- decisions/` has the originals. New decisions go below, oldest
first, using the template in [README.md](README.md).
