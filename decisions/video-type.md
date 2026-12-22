# Video-type decisions

Why each kind of video is built as it is. Recipes: [STYLE.md](../STYLE.md) §8; checks: `models.problems`.

## Why it is built this way

- **Three types, no one-offs.** `sequence` (one flowing clip with sentences), `educational` (counted
  steps) and `flow` (chained moves: the whole flow, then each move named); a new kind is a new type. One movement gives three
  educational videos, **steps**, **fail** and **hook**; a fail video needs wrong takes, else ask or skip.
- **Hooks.** The leading `"hook": true` clips, ~2.1 s, real speed, the name card from frame 0, small
  at 1.3 s, off Touro's face, unless a kick knocks it away. Hook-only videos name it. A fail hook:
  wrong takes, each cut before Touro's own wag, then one wag clip, under one card.
- **Steps are Touro's fingers, and checked.** Each opens on its finger count (`intro`), the STEP
  number (never a name) landing opposite the raised `hand`, popping on the move's peak. `count` equals
  the step number and a kept count annotation; every annotated count has its step, each move is Touro's
  whole explanation and stops before his next count, a `move` appears once, the last step holds ≥ 0.7 s after `landing`.
- **The full move closes, a fun moment may tag it.** One `"outro": true` clip, "Like this: <move>",
  knocked off by its kick (may repeat the hook take), then sometimes one card-free `"fun"` cut.
  A steps video has no length cap: show each move clearly, drop only the standing between.

## Mistakes not to repeat

- Two finger wags, two steps showing the same turn, a count misread (four for five; read them on a
  zoomed crop of the hands), a count missed (negativa e rolê's step 4 ran on through Touro's "5"):
  hence the count and `move` checks. Never repeat a gesture or a move.
- A full-size hook card covered the face and the wag: it snaps small now. Rejected: slow-motion fail
  openings, reframing (zoom-out, title band) to keep the card off the face, and named steps.
- A loose last move: compare every take for the best held landing; none (a back flip), no video.
- PR 40's auto edits: aú batido in aú, a finta as one long take, "Move 6/9" cards. Hence `flow`.

## Log

Compacted on 2026-12-04; `git log -- decisions/` has the originals. New entries below ([template](README.md)).

- **2026-12-19, step numbers checked** ("fix step 5 as it still shows step 4"): `count_problems`.
- **2026-12-19, fun tags** ("fun moves … to the camera", as a "closing tag"): one card-free `fun` cut.
- **2026-12-19, flows first, names always, own footage only** ("start with flow and then break
  down"): the `flow` type; `check` rejects "Move N"/unnamed-N and other projects' clips.
- **2026-12-21, steps show the whole explanation** ("never cut explainations in the middle"): no
  step or video length cap for steps; a step only stops before Touro's next count.

### 2026-12-22: A flow cuts its ginga (bkavlak)

**Feedback:** "flow is not flow here they should be cut if there are ginga between".
**Decision:** The whole flow may be several hook clips of one take, its moves back to back.
