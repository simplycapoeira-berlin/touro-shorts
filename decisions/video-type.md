# Video-type decisions

Why each kind of video is built the way it is. The recipes are in [STYLE.md](../STYLE.md) §8; the
checks are in `models.problems` and `models.step_problems`.

## Why it is built this way

- **Two types, no one-offs.** `sequence` (one flowing clip with sentences) and `educational`
  (counted steps). A new kind of video is a new type with a recipe, a decision and an example edit.
  The output carries its type in its metadata.
- **One movement, three videos.** A project is one movement, and its shoot gives three
  `educational` videos: **steps** (hook → counted steps → the full move as `outro`), **fail**
  ("Not like this" fail hook + Touro's gesture → steps → the full move) and **hook** (the one best
  take alone, with its name card and kick). A fail video needs wrong takes; without them, ask or skip it.
- **Hooks.** The leading `"hook": true` clips, ~2.1 s, real speed. The card shows the move's name
  (`text`, else "In <n> steps") from frame 0 and snaps small at 1.3 s so it doesn't cover Touro's
  face, unless the hook's kick knocks it away. A hook-only video must name its move.
- **Fail hook.** Several wrong takes, each cut before Touro's own wag, then one wag clip, under one card.
- **Steps are Touro's fingers.** Each step opens with its finger count (`intro`, ~0.8 s), and the
  STEP number lands on it, opposite the raised `hand`. Steps are numbers, never names ("keep our
  style"). The move cut is peak −1.4 s / +1.3 s (2.7 s), so the number pops on the peak.
- **Footage facts are written down and checked.** `count` equals the step number, a `move` appears
  once, and the last step holds ≥ 0.7 s after its `landing`. A count may pair with a cleaner rep of
  its move from the same clip, as long as they don't overlap.
- **The full move closes.** One `"outro": true` last clip, "Like this: <move>", knocked off by its
  kick. It may repeat the hook take.
- **Length.** ≤ 20 s; +7 s with a fail hook, +3 s with an outro.

## Mistakes not to repeat

- Two finger wags in one video, and two steps showing the same turn (a take that counts "2" twice):
  hence the count and `move` checks. Never repeat a gesture or a move.
- A finger count misread (four for five): read counts on a zoomed crop of the hands.
- A full-size hook card covered the face and the wag for the whole hook: it snaps small now.
- Rejected openings: slow-motion fail sequences, and reframing (zoom-out, title band) to keep the
  card off the face. Named steps were rejected too.
- A loose last move: whether a landing is *good* still needs eyes; compare every take and pick the
  best. No clean, held landing (the student's back flip), no video.
- A hook-only edit without `text` read "In 0 steps".

## Log

Compacted on 2026-12-04 from 4 files (movement names and mock hooks, fail hooks and footage checks,
outro, one movement three videos); `git log -- decisions/` has the originals. New decisions go
below, oldest first, using the template in [README.md](README.md).
