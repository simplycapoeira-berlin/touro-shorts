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
- **License CC BY 4.0**, knowingly (Creative Commons advises against it for code). The fonts keep
  the OFL, the TOURO and Simplesmente Capoeira logos are excluded, and footage is never in the repo.
- **All data in one folder.** Projects, annotations, the inbox and previews live in `data/` (or
  `$TOURO_DATA`), every stored path relative to it, so the folder moves without changing a file.
- **One project per movement, in a `<yymmdd>-<move>` folder** (shoot date first, so they list in
  shoot order). Edits, raw clips and renders sit together; new footage lands in the inbox, Claude
  tags annotation segments with a project, and `sort` moves the clips.
- **Look at footage before cutting.** `annotate` proposes segments, Claude labels and rates them, the
  user keeps or rejects them on the review page, and rejections with "avoid this" become shared
  lessons that Claude applies to the next shoot. An edit naming `annotations` cuts only kept segments.
- **The studio is Claude Code itself.** One chat-first page, run headless in this repo, so it follows
  the same skills and rules; no separate app duplicating them. Local only (127.0.0.1), posts must be
  JSON from the page's own origin, Claude runs only `touro-shorts`, ffmpeg and file edits, and uploads
  never overwrite a clip. Its pages are ES modules with two backends (local server, installed
  claude.ai app) offering the same five calls. It opens on Start (Projectify asks Claude to group the
  inbox and waits for an OK before `sort`), then Projects. Installed, its icon is the Verein logo.
- **Pages open themselves.** `review` opens the browser and takes any free port when 8771 is busy.

## Mistakes not to repeat

- Copies of the same fact drifted (three field references, README examples that failed
  validation, two different cut lengths): link to one place and let the tests check it.
- A fixed port failed when another app held it; a launcher with machine paths belongs on the
  user's Desktop, never in the repo. No machine-specific paths are committed anywhere.

## Log

Compacted on 2026-12-04: 35 decision files became five area files (reasons, mistakes, log),
replacing "never rewrite an old decision"; `git log -- decisions/` has the originals. New decisions
go below, oldest first, using the template in [README.md](README.md).

### 2026-12-04: All data in one folder (project owner)

**Feedback:** "Migrate all data folders into one data folder so that users can easily share data …"

**Decision:** `projects/`, `annotations/`, `in/` and `out/` moved into `data/` (216 files checked).
`data.py` resolves data paths against `$TOURO_DATA`, else `data/`; shell tools need the `data/` prefix.

### 2026-12-09: The studio app wears the Verein logo (project owner)

**Feedback:** "Let's use our Verein logo … when we install this app on our desktop."

**Decision:** The installed studio's icon is the Simplesmente Capoeira logo (`web/logo.png`, 256 px),
set on every load, replacing a drawn "ts" tile. The logo is not under the repo's license.

### 2026-12-19: Project folders start with their shoot date (project owner)

**Feedback:** "Let's rename and order the projects first according to their date of shot."

**Decision:** All 17 folders renamed to `<yymmdd>-<move>` (filming date from the clips, Berlin time),
e.g. `261201-armada`, with every path and tag rewritten. Edit file names keep their own date.

### 2026-12-19: Recurring jobs become skills (project owner)

**Feedback:** "Let's create skills for our regular things … so that later you can also be aware …"

**Decision:** From the project's history, `projectify` (inbox to dated projects), `movement-videos`
(a move's steps, hook and fail videos, covers) and `ship-work` (hand over, commit, finish) join.
