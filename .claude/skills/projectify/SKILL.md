---
name: projectify
description: Bring new raw clips from the inbox (the store's bronze/inbox/) into projects, one per movement - look, group, name, annotate, review, sort. Also renaming a project or a move. Use when asked to projectify, sort or name new footage. Making the videos afterwards is movement-videos.
---

# Projectify

How a shoot becomes projects, one per movement ([decisions/process.md](../../../decisions/process.md)).
**Nothing moves until the user says OK** (step 5).

## Steps

1. **List the inbox** with each clip's length and shoot date (`format_tags=creation_time`), the shoot id `<yymmdd>`.
   Read `silver/annotations/lessons.json` before you look at anything.
2. **Look at every clip** on a 1-2 fps sheet (`touro-shorts sheet <clip>`). One line each: who
   (Touro, Nego, a student), which move, and whether it is a finger-counted steps take, a full
   take, a fail, a fun camera moment, or unusable.
3. **Group clips by the move they show,** from each clip's own frames: usually a hook take, then
   a counted steps take. An existing project's move joins it; chained moves are a `flow`.
4. **Name each group** `<yymmdd>-<move>`: shoot date, then the move in lowercase ASCII with
   hyphens (Aú sem mão → `au-sem-mao`). Can't tell the move? `<yymmdd>-unnamed-<n>` (n continues
   the highest in use) and ask the user.
5. **Propose, then wait.** One short list: project, clips, what it shows, its type and the videos
   it can give. Say which clips are missing or unusable. Stop for the user's OK.
6. **Annotate:** `uv run touro-shorts annotate <yymmdd> bronze/inbox/<clip>.MOV ...`, then label
   every segment from frames (`annotations.LABELS`), write `estimate` 1-5, `flags` from the lessons,
   `tags` from `src/touro_shorts/tags.json` (a new one gets its meaning there), `project`; note fun moments.
7. **Review** (`touro-shorts review silver/annotations/<yymmdd>.json`) when picks are uncertain.
8. **Sort:** `uv run touro-shorts sort silver/annotations/<yymmdd>.json` moves clips into
   `bronze/<project>/` and rewrites every path. Then `uv run touro-shorts check`, report the list.

## Renaming a project or a move

When the user names an `unnamed-*` move (or renames one): rename its folder in every layer, its
edits, and every `project` tag and path (`grep -rl <old>` in the store); hook and outro `text` get
the real name with accents; re-render the affected edits; `check`. Save the name in project memory.

## Done when

Every clip is annotated in a `bronze/<project>/` the user agreed to, and `check` is clean.

## Mistakes not to repeat

- Sorting before the user agreed to the groups and names.
- Guessed move names: the user knows the capoeira, ask.
- One project per session: sessions drill 2-3 moves; name each clip's move from its own frames.
- A note per clip instead of segments (Dec 8-18): label every candidate (counts, fails, wags, rest).
- A clip filmed partly from behind or without counts still belongs to its move; say so, don't drop it.
- Variants are separate moves: aú batido's steps (onto one hand) were sorted into aú. Compare each take's peak.
- Undated folders broke the shoot order: always prefix the shoot date.
