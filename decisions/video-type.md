# Video-type decisions

Why each kind of video is built the way it is. The recipes are in [STYLE.md](../STYLE.md) §8; the
checks are in `models.problems` and `models.step_problems`.

## Why it is built this way

- **Two types, no one-offs.** `sequence` (one flowing clip with sentences) and `educational` (counted
  steps), carried in the output's metadata. A new kind of video is a new type, recipe, decision and example edit.
- **One movement, three videos.** A project is one movement; its shoot gives a steps, a fail and a
  hook video (STYLE.md §8). A fail video needs wrong takes; without them, ask or skip it.
- **Hooks.** The leading `"hook": true` clips, real speed. The card names the move from frame 0 and
  snaps small so it doesn't cover Touro's face, unless the hook's kick knocks it away. A hook-only
  video must name its move. A fail hook: wrong takes, each cut before Touro's own wag, then one wag.
- **Steps are Touro's fingers.** Each step opens with its finger count (`intro`, ~0.8 s), and the
  STEP number lands on it, opposite the raised `hand`. Steps are numbers, never names ("keep our
  style"). The move cut has a fixed lead, so the number pops on the peak.
- **Footage facts are written down and checked.** `count` equals the step number, a `move` appears
  once, and the last step holds ≥ 0.7 s after its `landing`. A count may pair with a cleaner rep of
  its move from the same clip, as long as they don't overlap.
- **The full move closes; a fun moment may tag it.** One `"outro": true` clip, "Like this: <move>",
  knocked off by its kick (may repeat the hook take). Then, sometimes, a short card-free `"fun"` tag.

## Mistakes not to repeat

- Two finger wags in one video, and two steps showing the same turn (a take that counts "2" twice):
  hence the count and `move` checks. Never repeat a gesture or a move.
- A finger count misread (four for five): read counts on a zoomed crop of the hands.
- A full-size hook card covered the face and the wag for the whole hook: it snaps small now. A
  hook-only edit without `text` read "In 0 steps".
- Rejected openings: slow-motion fail sequences, and reframing (zoom-out, title band) to keep the
  card off the face. Named steps were rejected too.
- A loose last move: whether a landing is *good* still needs eyes; compare every take and pick the
  best. No clean, held landing (the student's back flip), no video.

## Log

Compacted on 2026-12-04 from 4 files (`git log -- decisions/`). New decisions below, oldest first ([template](README.md)).

### 2026-12-19: Fun camera moments close a video (bkavlak)

**Feedback:** "fun moves where touro and nego making some moves to the camera", sometimes; where: "closing tag".

**Decision:** New annotation label `fun`, found by Claude on a one-frame-per-second `sheet` of the
clip. An edit may end on one `"fun": true` cut, ≤ 2.5 s, real speed, no card (`models.fun_problems`).
