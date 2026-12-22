---
name: movement-videos
description: Make the set of videos for one movement project - steps, hook-only and fail videos, plus their Instagram covers. Use when asked to edit a project, make "the video" for a move, or make steps, hook or fail versions. Each single edit inside follows capoeira-shorts.
---

# Movement videos

One movement gives three `educational` videos (recipes: STYLE.md §8, reasons:
[decisions/video-type.md](../../../decisions/video-type.md)). This skill is the order of work;
each edit follows `capoeira-shorts` steps 6-9. Moves chained in one flow (finta, movimentos) are a
`flow`: the whole flow, then each move alone, each card naming it. A sentence clip is a `sequence`.

## Steps

1. **Read the project:** raw clips (`bronze/<p>/`), edits (`gold/<p>/edits/`), annotation segments
   (kept, best `score` or `estimate` first) and the move's name; none yet (unnamed-N)? Ask first:
   `check` refuses index names. Look at every take: one that shows another move goes back to `projectify`.
2. **Steps** `<yymmdd>-<move>-steps.json` (edit date), copied from the closest earlier steps edit,
   never a blank file:
   - hook: the take with the most action, real speed, its card names the move (`text`) and the
     kick knocks it off (`kick`, `kick_at`);
   - every step Touro counts: `intro` on the fingers, `count`/`move`/`hand` read on zoomed
     frames, `landing` on the last;
   - the full move as `outro` ("Like this: <move>").
3. **Hook** `<yymmdd>-<move>-hook.json`: the steps edit's hook clip alone, with its name card.
4. **Fail** `<yymmdd>-<move>-fail.json`, only if the shoot has wrong takes and Touro's wag
   (`fail` and `reaction`): the fail hook, then the same steps and outro. No fails: say so, skip it.
5. **Check, render, look:** `uv run touro-shorts check`, `uv run touro-shorts render
   gold/<p>/edits/<file>.json` for each, then frames (`capoeira-shorts` step 9): each STEP number
   matches the fingers; no step runs into the next count.
6. **Covers:** `uv run touro-shorts thumbnail gold/<p>/edits/<file>.json` for each video; look at
   them (the move at its peak, the card off Touro). Never put a newer one over a cover the user made in the app (`jobs`).
7. **Report** each video with its version, length and one line per choice; then `ship-work`.

## Variants the user has asked for

- A name card first ("showing the name first"): the hook's `text` is the move's name.
- Another player (Nego): same design, same recipe; label the player in the project notes.
- A fun camera moment: at most one per video, only as a closing tag after the last move,
  real speed, no card, and only when the user asks for it.

## Done when

Every video `check`s clean, its frames and cover were looked at, and the user has the versions.

## Mistakes not to repeat

When the user spots one, fix the edit, render anew and make it impossible: a rule in
`models.problems` with a test, plus a decision. Examples: step length and count matching; PR 40's
names, own-footage and `flow` rules.
