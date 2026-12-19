---
name: capoeira-shorts
description: Make or revise a Simplesmente Capoeira Instagram short (sequence or educational type) from raw clips and text, with cuts, slow motion and movement-timed brand text. Use when given capoeira clips (e.g. in data/in/) and text, or feedback on a rendered short.
---

# Capoeira shorts

The working procedure for one short from raw clips plus a little text (new footage goes through
`projectify` first; a move's set of videos follows `movement-videos`). **Read STYLE.md first:** it holds every taste rule (§1–4) and the recipe of each video type (§8). This skill
never repeats them. The edit fields are in the README. Don't invent a new look: if something
isn't covered, ask, then record the answer (STYLE.md + a decision).

## Procedure

0. **Brief, annotate, review.** Ask once for what's missing (movement, format, clips, texts).
   `touro-shorts annotate`, label segments from frames, flag `data/annotations/lessons.json` matches
   (`suggest`, `flags`), rate takes (`estimate` 1-5). Mark `fun` segments too: Touro or Nego playing
   to the camera (grin, pose, wag, dance; not a finger count). The user picks in `touro-shorts review`;
   cut only kept segments (`annotations`), best-scored first. **Classify** on `touro-shorts sheet <clip>`
   (every second of the clip, timestamped, in `data/out/sheets/`):
   - One continuous flowing clip → `sequence`.
   - Several "stand, show one move, return" clips → `educational`, one step per clip in
     recording order.
   - Clips that fit neither → ask the user.
   - Check the audio too (`astats`). Silent intros can be cut; speech only if the user agrees.
1. **Find when.** `uv run touro-shorts peaks "<clip>"` prints the strongest motion moments.
2. **Find where.** Peaks say when, not where, and they also fire on turns and steps. Confirm
   every move on a 10–15 fps sheet:
   `ffmpeg -ss <t> -t 2.4 -i data/<clip> -vf "fps=10,scale=108:-2,tile=24x1" -frames:v 1 sheet.png`.
   Note when the upper band is clear and which way each kick sweeps. For a finger count, use a
   zoomed crop of the upper body (`crop=900:900:600:750` on 2160×3840 iPhone footage).
3. **Write the edit** in `data/projects/<project>/<yymmdd>-<name>.json` (one folder per video), with
   cuts and cards following STYLE.md §8. In a sequence, timeline time = hook length + (source
   time − body start). In an educational edit, write what you saw on the frames: each step's
   `count`, `move` and `hand`, and the last step's `landing` (pick the take that lands best).
   Keep the shape: hook → counted steps → full move (`outro`). Missing counts? Look closer.
4. **Check it:** `uv run pytest` validates every edit.
5. **Render:** `uv run touro-shorts render projects/<project>/<file>.json` prints the new version
   (`data/projects/<project>/out/<name>-v<n>.mp4`), or "unchanged". Then `touro-shorts push <project> gold` (every version lives in gold).
6. **Look at it.** Extract frames at `in`, `hit`, mid-hold and the exit or kick impact (cropped
   to the top 1100 px, stacked with `hstack`). Check:
   - no letter collisions;
   - text clear of the head and body at rest, and of the raised fingers;
   - the kick impact lands on the foot (±2 frames).
   Fix and render again before showing the user.
7. **Send the render** (its version, one line per change). **On feedback:** edit the JSON or a
   `src/touro_shorts/cards.py` constant; a rule change updates STYLE.md + a decision (AGENTS.md).
8. **Hand over** with the `ship-work` skill (commit only your files). Only when asked:
   `share <project> <file>` a version, `drop` one, `clean`, then `archive`; raw clips go only on request,
   after the archive. After `sort`: `push <project> bronze`; after the review: `slice <project>` (silver).
