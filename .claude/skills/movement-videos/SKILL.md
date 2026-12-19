---
name: movement-videos
description: Make the set of videos for one movement project - steps, hook-only and fail videos, plus their Instagram covers. Use when asked to edit a project, make "the video" for a move, or make steps, hook or fail versions.
---

# Movement videos

One movement gives three `educational` videos (recipes: STYLE.md §8, reasons:
[decisions/video-type.md](../../../decisions/video-type.md)). This skill is the order of work;
each single edit follows the `capoeira-shorts` skill. A flowing clip with a sentence is a
`sequence` instead: one edit, `capoeira-shorts` alone.

## Order

1. **Read the project:** its raw clips (`bronze/<p>/`), its edits, its annotation segments (kept, best `score`
   or `estimate` first) and the name of the move. No name yet? Ask (see `projectify`).
2. **Steps** `<yymmdd>-<move>-steps.json` (edit date): hook = the take with the most action,
   real speed, its card names the move (`text`) and the kick knocks it off (`kick`, `kick_at`);
   then every step Touro counts, `intro` on the fingers, `count`/`move`/`hand` read on zoomed
   frames, `landing` on the last; then the full move as `outro` ("Like this: <move>").
   Copy the closest earlier steps edit as the template, never start from a blank file.
3. **Hook** `<yymmdd>-<move>-hook.json`: the steps edit's hook clip alone, with its name card.
4. **Fail** `<yymmdd>-<move>-fail.json`, only if the shoot has wrong takes and Touro's wag
   (annotation `fail` and `reaction`): the fail hook, then the same steps and outro. No fails:
   say so and skip it.
5. **Validate, render, look:** `uv run pytest tests/test_edits.py` (fast), then
   `uv run touro-shorts render gold/<p>/edits/<file>.json` for each, then frames as in
   `capoeira-shorts` step 6. Check that every STEP number matches the fingers on screen and that
   no step runs on into the next count.
6. **Covers:** `uv run touro-shorts thumbnail gold/<p>/edits/<file>.json` for each video; look at
   them (the move at its peak, the card off Touro).
7. **Report** each video with its version, length and one line per choice you made; then
   follow `ship-work`.

## When the user spots a mistake

Fix the edit, render a new version, and make the mistake impossible next time: a rule in
`models.problems` or `models.step_problems` with a test, plus a Log entry in the area's decision
file (AGENTS.md). Example: a step 4 that ran on through Touro's "5" led to the step length and
count-matching rules.

## Variants the user has asked for

- A name card first ("showing the name first"): the hook's `text` is the move's name.
- Another player (Nego): same design, same recipe; label the player in the project notes.
- A fun camera moment: at most one per video, only as a closing tag after the last move,
  real speed, no card, and only when the user asks for it.
