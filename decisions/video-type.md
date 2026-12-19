# Video-type decisions

Why each kind of video is built the way it is. The recipes are in [STYLE.md](../STYLE.md) §8; the
checks are in `models.problems` and `models.step_problems`.

## Why it is built this way

- **Two types, no one-offs.** `sequence` (one flowing clip with sentences) and `educational` (counted
  steps). A new kind of video is a new type with a recipe, a decision and an example edit.
- **One movement, three videos.** A project's shoot gives three `educational` videos, **steps**,
  **fail** and **hook** (STYLE.md §8). A fail video needs wrong takes; without them, ask or skip it.
- **Hooks.** The leading `"hook": true` clips, ~2.1 s, real speed. The name card shows from frame 0
  and snaps small at 1.3 s, off Touro's face, unless a kick knocks it away. Hook-only videos name it.
- **Fail hook.** Several wrong takes, each cut before Touro's own wag, then one wag clip, under one card.
- **Steps are Touro's fingers.** Each step opens with its finger count (`intro`), the STEP number
  landing on it opposite the raised `hand`; numbers, never names. The number pops on the move's peak.
- **Footage facts are written down and checked.** `count` equals the step number and a kept count
  annotation; every annotated count has its step and no move (≤ 4.5 s) holds one; a `move` appears
  once; the last step holds ≥ 0.7 s after its `landing`. A count may pair with a cleaner rep.
- **The full move closes.** One `"outro": true` last clip, "Like this: <move>", knocked off by its
  kick. It may repeat the hook take.
- **Length.** ≤ 20 s; +7 s with a fail hook, +3 s with an outro.

## Mistakes not to repeat

- Two finger wags in one video, and two steps showing the same turn (a take that counts "2" twice):
  hence the count and `move` checks. Never repeat a gesture or a move.
- A finger count misread (four for five): read counts on a zoomed crop of the hands. A count missed:
  negativa e rolê's step 4 ran on through Touro's "5", so step 5 played under the step 4 card.
- A full-size hook card covered the face and the wag for the whole hook: it snaps small now.
- Rejected openings: slow-motion fail sequences, and reframing (zoom-out, title band) to keep the
  card off the face. Named steps were rejected too.
- A loose last move: whether a landing is *good* still needs eyes; compare every take and pick the
  best. No clean, held landing (the student's back flip), no video.
- A hook-only edit without `text` read "In 0 steps".

## Log

Compacted on 2026-12-04; `git log -- decisions/` has the originals. New entries below ([template](README.md)).

### 2026-12-19: Step numbers are checked against the annotated counts (project owner)

**Feedback:** "fix step 5 as it still shows step 4 … we need to have such logical rules to prevent these awkward mistakes."

**Decision:** `annotations.count_problems` checks step numbers against kept counts; a move is ≤ 4.5 s.
