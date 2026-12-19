# Video-type decisions

Why each kind of video is built as it is. Recipes: [STYLE.md](../STYLE.md) §8; checks: `models.problems`.

## Why it is built this way

- **Two types, no one-offs.** `sequence` (one flowing clip with sentences) and `educational` (counted
  steps); a new kind is a new type, recipe, decision and example edit. One movement gives three
  educational videos, **steps**, **fail** and **hook**; a fail video needs wrong takes, else ask or skip.
- **Hooks.** The leading `"hook": true` clips, ~2.1 s, real speed, the name card from frame 0, small
  at 1.3 s, off Touro's face, unless a kick knocks it away. Hook-only videos name it. A fail hook:
  wrong takes, each cut before Touro's own wag, then one wag clip, under one card.
- **Steps are Touro's fingers, and checked.** Each opens on its finger count (`intro`), the STEP
  number (never a name) landing opposite the raised `hand`, popping on the move's peak. `count` equals
  the step number and a kept count annotation; every annotated count has its step, no move (≤ 4.5 s)
  holds one, a `move` appears once, the last step holds ≥ 0.7 s after `landing`.
- **The full move closes, a fun moment may tag it.** One `"outro": true` clip, "Like this: <move>",
  knocked off by its kick (may repeat the hook take), then sometimes one card-free `"fun"` cut.
  Length ≤ 20 s; +7 s with a fail hook, +3 s with an outro, +2.5 s with a fun tag.

## Mistakes not to repeat

- Two finger wags, two steps showing the same turn, a count misread (four for five; read them on a
  zoomed crop of the hands), a count missed (negativa e rolê's step 4 ran on through Touro's "5"):
  hence the count and `move` checks. Never repeat a gesture or a move.
- A full-size hook card covered the face and the wag: it snaps small now. Rejected: slow-motion fail
  openings, reframing (zoom-out, title band) to keep the card off the face, and named steps.
- A loose last move: whether a landing is *good* still needs eyes; compare every take and pick the
  best. No clean, held landing (the student's back flip), no video.

## Log

Compacted on 2026-12-04; `git log -- decisions/` has the originals. New entries below ([template](README.md)).

### 2026-12-19: Step numbers are checked against the annotated counts (project owner)

**Feedback:** "fix step 5 as it still shows step 4 … we need to have such logical rules to prevent these awkward mistakes."

**Decision:** `annotations.count_problems` checks step numbers against kept counts; a move is ≤ 4.5 s.

### 2026-12-19: Fun camera moments close a video (bkavlak)

**Feedback:** "fun moves where touro and nego making some moves to the camera", sometimes; where: "closing tag".

**Decision:** A `fun` label, found on a one-frame-per-second `sheet`; an edit may end on one such cut.
