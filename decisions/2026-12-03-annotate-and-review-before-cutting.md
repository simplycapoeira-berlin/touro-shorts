# Annotate and review the footage before cutting; rejections become lessons

- **Date:** 2026-12-03
- **Requested by:** project owner
- **Area:** process

## Feedback

"We are creating so many versions to reach our goals. We are a bit drifting now." The user asked
for an annotation step: Claude labels many videos first (Touro showing a step, a move, …), and
users see them by label, clean and select, and say "not that part", "only until here", "avoid this
type". The system should improve as people give more input, e.g. never again use a loose move
where Touro is about to fall.

## Decision

- `touro-shorts annotate <shoot> <clips>` adds candidate segments around motion peaks to
  `annotations/<shoot>.json`; Claude labels each from frames (count, move, fail, reaction, talk, rest).
- `touro-shorts review` opens a local page (127.0.0.1, nothing uploaded) that plays each segment from
  the raw clip. The user filters by label, review state and clip, keeps or rejects, trims or extends it with a
  two-handle slider (5 s of the clip either side), writes directions, and ticks "avoid this in every shoot" on a rejection.
- Those reasons go to `annotations/lessons.json`, shared by all shoots. Claude reads the lessons before
  labelling the next shoot and pre-flags matches (`suggest`, `flags`); the page shows how often the
  user agreed with Claude's suggestions, so the lessons can be measured and sharpened. This is the
  "transfer learning": examples plus rules Claude applies, not a trained model. A model can come
  later, once enough labelled segments exist, and the files are already its training data.
- Every take can be rated 1 (poor) to 5 (best): the user's `score` with stars on the page, Claude's
  `estimate` from frames. The page sorts best first; edits use the best-scored kept take of a move.
- An edit that names `annotations` may only cut inside kept segments (`models.problems`).
- Seeded with the Dec 1 shoot: the 65 approved segments of the Dec 1 edits are kept, the 28 unused
  candidates are labelled with suggestions, and five lessons come from this week's feedback.
