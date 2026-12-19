---
name: projectify
description: Bring new raw clips from the inbox (the store's bronze/inbox/) into projects, one per movement - classify, name, annotate, tag, review, sort. Also renaming a project or a move. Use when asked to projectify, sort or name new footage.
---

# Projectify

The way a shoot becomes projects, as done for every shoot so far. A project is one movement
([decisions/process.md](../../../decisions/process.md)); its videos come after, with the
`movement-videos` skill. Nothing moves until the user says OK.

## Procedure

1. **List the inbox** with each clip's length and shoot date (`ffprobe -show_entries
   format_tags=creation_time`). Clips of one shoot share a date; the shoot id is `<yymmdd>`.
   Read `silver/annotations/lessons.json` before you look at anything.
2. **Look at every clip** on a 1-2 fps sheet (see the `capoeira-shorts` skill, step 0, for the
   tile size). Say in one line what each shows: who (Touro, Nego, a student), which move, whether
   it is a finger-counted steps take, a full take, a fail, a fun camera moment, or unusable.
3. **Group clips by the video they serve.** Usually a short hook take followed by a counted steps
   take of the same move, recorded back to back. A clip of an existing project's move joins that
   project. One continuous flowing clip is a `sequence` project.
4. **Name each group** `<yymmdd>-<move>`: the shoot date, then the move in lowercase ASCII with
   hyphens (Aú sem mão → `au-sem-mao`). Never guess a move name: if you can't tell, call it
   `<yymmdd>-unnamed-<n>` (n continues the highest in use) and ask the user for the name.
5. **Propose, then wait.** One short list: project, clips, what it shows, its goal (type and the
   three videos it can give). Say which clips are missing or unusable. Stop for the user's OK.
6. **Annotate:** `uv run touro-shorts annotate <yymmdd> bronze/inbox/<clip>.MOV ...`, then label every
   segment from frames (`count`, `move`, `fail`, `reaction`, `talk`, `rest`), write `estimate`
   1-5, `flags` from the lessons, and tag `project`. Fun moments: label and note them for the user.
7. **Let the user check** with `uv run touro-shorts review silver/annotations/<yymmdd>.json` when picks are
   uncertain; otherwise say the review page is there.
8. **Sort:** `uv run touro-shorts sort silver/annotations/<yymmdd>.json` moves clips into
   `bronze/<project>/` and rewrites every path. Then `uv run touro-shorts check` and report the list.

## Renaming a project or a move

When the user names an `unnamed-*` move (or renames one), rename its folder in every layer, its
edit files and every `project` tag and path in `silver/annotations/` and `gold/*/edits/`
(`grep -rl <old>` in the store), change hook and outro `text` to the real name with its accents, re-render
the affected edits, and run `check`. Save the name in project memory too.

## Mistakes not to repeat

- Sorting before the user agreed to the groups and names.
- Guessed move names: the user knows the capoeira, ask.
- One project for a whole session: a session often drills 2-3 moves (Dec 8 mixed aú and compasso,
  Dec 15 three moves). Name each clip's move from its own frames; split where the pattern differs.
- A clip filmed partly from behind or without counts still belongs to its move; say so, don't drop it.
- Undated folders made the list hard to read in shoot order: always prefix the shoot date.
