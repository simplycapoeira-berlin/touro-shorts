---
name: capoeira-shorts
description: Make or revise one Simplesmente Capoeira short (sequence or educational) from raw clips and text - cuts, slow motion, movement-timed brand text, render, check frames. Use for any single edit, a revision, or feedback on a render. New footage goes to projectify first; a move's full set of videos is movement-videos.
---

# Capoeira shorts

One edit, from clips plus a little text to a checked render. **Read STYLE.md first:** taste rules
(§1–4) and each type's recipe (§8) live there and are checked by `touro-shorts check`; this skill
never repeats them. Not covered? Ask, then record the answer (STYLE.md + a decision).

## Steps

1. **Brief.** Ask once for what's missing: movement, type, clips, texts.
2. **Annotate and pick.** `touro-shorts annotate`, label segments from frames, flag
   `silver/annotations/lessons.json` matches (`suggest`, `flags`), rate takes (`estimate` 1-5),
   mark `fun` segments (Touro or Nego playing to the camera, not a finger count). The user picks
   in `touro-shorts review`; cut only kept segments, best-scored first.
3. **Classify** on `touro-shorts sheet <clip>` (every second, timestamped, in `silver/sheets/`): one
   continuous flowing clip is a `sequence`; "stand, show one move, return" clips are `educational`,
   one step per clip in recording order; anything else, ask. Check the audio (`astats`): silent
   intros can go, speech only if the user agrees.
4. **Find when:** `uv run touro-shorts peaks "<clip>"`. They also fire on turns and steps, so
5. **find where**, confirming every move on a 10-15 fps sheet:
   `ffmpeg -ss <t> -t 2.4 -i "<store>/<clip>" -vf "fps=10,scale=108:-2,tile=24x1" -frames:v 1 sheet.png`.
   Note when the upper band is clear and which way each kick sweeps. Finger counts: zoom the upper
   body (`crop=900:900:600:750` on 2160×3840 iPhone footage).
6. **Write the edit** `gold/<project>/edits/<yymmdd>-<name>.json` per STYLE.md §8, copying the
   closest earlier edit. Sequence: timeline time = hook length + (source time − body start).
   Educational: each step's `count`, `move`, `hand` as seen on frames, `landing` on the last;
   shape hook → counted steps → full move (`outro`). Missing counts? Look closer.
7. **Check:** `uv run touro-shorts check` lists every broken rule at once. Fix them all.
8. **Render:** `uv run touro-shorts render gold/<project>/edits/<file>.json` prints the new version
   (`gold/<project>/<name>-v<n>.mp4`) or "unchanged".
9. **Look.** Frames at `in`, `hit`, mid-hold and the exit or kick impact, top 1100 px, `hstack`ed.
   Fix and render again until all three hold:
   - no letter collisions;
   - text clear of the head and body at rest, and of the raised fingers;
   - the kick impact lands on the foot (±2 frames).
10. **Hand over** with `ship-work`: the version, one line per change. **On feedback:** edit the
    JSON or a `src/touro_shorts/cards.py` constant and render anew; a rule change follows AGENTS.md.

## Done when

`check` is clean, the render's frames pass step 9, and the user has its version.

## Mistakes not to repeat

- A new look invented for one edit instead of asking and recording it as a rule.
- Filler card text ("Show one kick / throw another") over a chained flow: text names the move, and a flow is a `flow`.
