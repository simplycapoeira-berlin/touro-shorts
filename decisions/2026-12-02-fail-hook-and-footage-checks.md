# fail hooks, and checks on what the footage shows

- **Date:** 2026-12-02
- **Requested by:** project owner
- **Area:** video-type

## Feedback

Make step-by-step videos that open with a fail ("Not like this"), then Touro's disapproving wag
and "come here", then the 5 steps. One version per fail, and one with all three fails. Do not
show the same gesture twice (one version had two wags), the steps must be correct and flow
(two steps showed the same turn), the last step must have a good landing, and add logical
rules so these editing mistakes can't happen again. Rejected along the way: slow-motion fail
sequences, and reframed openings (zoom-out, title band) to keep the hook card off the face.

## Decision

- **Fail hook:** the hook may be several clips (the leading `"hook": true` clips) under one
  "Not like this" card: fail takes, each cut before Touro's own wag, then IMG_7189's wag and
  "come here". Four armada edits (`261202-armada-steps-a..d`): fail 7186, 7187, 7188, all three.
- **Length:** ≤ 20 s, or ≤ 27 s with a fail hook; the owner approved the 22–26 s armada cuts.
- **Checked footage facts** (`models.step_problems`), written into the edit from the frames:
  `count` must equal the step number (IMG_7190 shows "2" twice, which is how two steps ended
  up showing the same turn; IMG_7191 is one clean 1→4 run), a `move` label may appear once,
  and the last step needs `landing` with ≥ 0.7 s held after it (`LANDING_HOLD`; the earlier
  videos hold 0.7–0.8 s, the armada's IMG_7192 landing 1.8 s). Existing edits got their counts
  and landings (read on frames), so the rules hold for every educational video.
- **`hand`:** a step's raised-hand side puts its card on the other side, overriding the
  left/right alternation, so the number never covers the fingers (steps 3 and 5 did).
- The checks catch a repeat or a wrong order; whether a landing is *good* still needs eyes:
  compare every take of the final move and pick the best.
