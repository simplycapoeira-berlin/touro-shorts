# Process decisions

Why the repo, the tools and the way people work together are set up as they are.
[AGENTS.md](../AGENTS.md) holds the rules; [PRODUCT.md](../PRODUCT.md) the product.

## Why it works this way

- **An app, not scripts.** The package `src/touro_shorts/`, one command `touro-shorts`, one module
  per area, so people working on different parts rarely touch the same file. `models.load`
  validates every edit before anything runs and lists every broken rule at once.
- **One instruction file for every agent.** AGENTS.md is read by Claude, Codex, Cursor and Copilot;
  CLAUDE.md only imports it and adds Claude's skills.
- **Tools, not instructions.** Every check is a hook in `.pre-commit-config.yaml` (ruff, format,
  mypy, vulture, pytest), run through `uv run` on every commit and as the `checks` job in CI.
  `main` is protected: pull requests only, `checks` must pass, the branch up to date, admins too.
- **Each fact lives in one place.** Docs link instead of copying; `tests/test_docs.py` checks links,
  commands, example edits and line budgets. A limit may be lowered any time, raised only by a decision.
- **The look is locked** by reference frames (`tests/goldens/`).
- **License CC BY 4.0**, knowingly (Creative Commons advises against it for code). The fonts keep
  the OFL, the TOURO logo is excluded, and footage is never in the repo.
- **All data in one folder.** Projects, annotations, the inbox and previews live in `data/`, or
  wherever `$TOURO_DATA` points, and every stored path is relative to it, so the folder can be
  shared or moved without changing a file.
- **One project per movement.** Its edits, raw clips and renders sit together; new footage lands in
  the inbox, Claude tags annotation segments with a project, and `sort` moves the clips.
- **Look at footage before cutting.** `annotate` proposes segments, Claude labels and rates them, the
  user keeps or rejects them on the review page, and rejections with "avoid this" become shared
  lessons that Claude applies to the next shoot. An edit naming `annotations` cuts only kept segments.
- **The studio is Claude Code itself.** One chat-first page, run headless in this repo, so it follows
  the same skills and rules; no separate app duplicating them. Local only (127.0.0.1), posts must be
  JSON from the page's own origin, Claude runs only `touro-shorts`, ffmpeg and file edits, and uploads
  never overwrite a clip. Its pages are ES modules with two backends (local server, installed
  claude.ai app) offering the same five calls. It opens on Start (Projectify asks Claude to group the
  inbox and waits for an OK before `sort`), then Projects.
- **Pages open themselves.** `review` opens the browser and takes any free port when 8771 is busy.
- **Decisions are compacted per area.** One file per area (style, video-type, pipeline, archive,
  process) with the current reasons and the mistakes not to repeat, instead of one file per
  request, so a reader gets the whole picture in one place.

## Mistakes not to repeat

- Copies of the same fact drifted (three field references, README examples that failed
  validation, two different cut lengths): link to one place and let the tests check it.
- Many versions without aligning first ("we are drifting"): annotate and agree on the picks
  before cutting.
- A fixed port failed when another app held it; a launcher with machine paths belongs on the
  user's Desktop, never in the repo. No machine-specific paths are committed anywhere.

## Log

Compacted on 2026-12-04 from 13 files (app structure, license, guardrails, product design, protect
main, anti-bloat, one folder per video, project folders, annotate and review, review opens in the
browser, studio, web modules, studio pages); `git log -- decisions/` has the originals. New
decisions go below, oldest first, using the template in [README.md](README.md).

### 2026-12-04: Compact the decisions into one file per area (project owner)

**Feedback:** "Compact the decisions … check all the decisions, overwrite the latest decisions, and
deliver all the decisions summarized in a way that previous mistakes are not done."

**Decision:** The 35 decision files became five area files, each with the current reasons, the
mistakes not to repeat, and a log. A new decision is a log entry in its area file, and when it
changes a reason or adds a mistake, the sections above it are updated in the same pull request
(this replaces "never rewrite an old decision"). The original files stay in git history.

### 2026-12-04: All data in one folder (project owner)

**Feedback:** "Migrate all data folders into one data folder so that users can easily share data and
just install data with different system can easily work. We gotta be careful that we don't break
anything."

**Decision:** `projects/`, `annotations/`, `in/` and `out/` moved into `data/` (216 files, names
and sizes checked before and after). `data.py` resolves every data path against `$TOURO_DATA`, else
`data/`, so no edit or annotation file changed and commands take the same paths as before. Shell
tools (ffmpeg, ls) need the `data/` prefix. The archive destination stays an ordinary path.
