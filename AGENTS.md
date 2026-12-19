# touro-shorts: instructions for AI agents

The shared instructions for every AI coding agent (Claude Code, Codex, Cursor, Copilot, …).
An AI editing assistant for capoeira video editors. Several people change this repo through
agents, each working on their own part, and everything meets on GitHub. Read before working:

- [PRODUCT.md](PRODUCT.md): what this product is, who it is for, its principles and feature map.
- [STYLE.md](STYLE.md): the current design rules. It is the source of truth for taste.
- [decisions/](decisions/): why each rule exists, and the mistakes not to repeat. One file per area.
- `.claude/skills/`: one skill per recurring job: `projectify` (inbox to projects), `movement-videos`
  (a move's steps, hook and fail videos), `capoeira-shorts` (one edit), `ship-work` (hand over,
  commit, finish) and `coding-principles` (how to change the code, and where each change goes).

## Where things live

The app is the package `src/touro_shorts/`, installed by `uv sync` with the command `touro-shorts`.

| Area | File | Change it when… |
|---|---|---|
| Text animation | `src/touro_shorts/cards.py` | the look or motion of text changes |
| Video types and edit rules | `src/touro_shorts/models.py` | a new type, a new edit field, or a new rule |
| Cutting, joining, grading | `src/touro_shorts/timeline.py` | how clips become one timeline |
| Covers | `src/touro_shorts/thumbnail.py` | how the Instagram cover is chosen or laid out |
| Render versions | `src/touro_shorts/versions.py` | how renders are numbered, kept or cleaned |
| Store, cold storage, Drive layers | `src/touro_shorts/store.py`, `archive.py`, `layers.py` | how finished edits are stored; how projects move bronze → silver → gold in the shared Drive |
| Commands | `src/touro_shorts/cli.py` | a new command; it only wires the modules together |
| Brand fonts | `src/touro_shorts/fonts/` | never, unless the brand changes (a decision) |
| Annotations, review page | `src/touro_shorts/annotations.py`, `review.py`, `web/review.*` | what clips show, how users pick them |
| Studio (chat page, desktop app) | `src/touro_shorts/studio.py`, `src/touro_shorts/web/` (one module per job) | how users talk to Claude, upload, see versions |
| Shoot annotations, lessons | `data/annotations/<shoot>.json`, `data/annotations/lessons.json` | a new shoot; a user's rejection reason |
| Projects | `data/projects/<project>/*.json` (+ its `in/` clips, `out/` renders) | a new video; one folder per video, see `projects.py` |
| Tests | `tests/` (reference frames in `tests/goldens/`, app features in `tests/features/`) | every rule and behaviour |

## Rules that always apply

- **Work on a branch and open a pull request.** `main` is protected: direct pushes are rejected,
  and a pull request merges only when it is up to date and its `checks` pass.
- **The checks are the hooks in `.pre-commit-config.yaml`.** Run `uv run pre-commit install`
  once; then they run on every commit, and CI runs the same hooks on every push. To run them by
  hand: `uv run pre-commit run --all-files`. A red check means stop and fix; never skip a hook
  (`--no-verify`) or weaken a check to get green.
- **Keep it small: each fact lives in one place.** Link to it instead of copying it, because
  copies drift apart. The hooks enforce this (complexity limit, dead code, and
  `tests/test_docs.py` for the docs). If a doc hits its line budget, cut duplication first.
  Lower a limit when you can, never raise one without a decision.
- **Every design or behaviour change** adds a Log entry to its area file in `decisions/`
  (template in `decisions/README.md`), keeps that file's summary true, and updates the matching
  STYLE.md section, in the same pull request. Read the area's mistakes before you start.
- **The look is locked by reference frames** (`tests/test_goldens.py`). Changing how text looks
  or moves needs a decision first, then `UPDATE_GOLDENS=1 uv run pytest tests/test_goldens.py`,
  with the new PNGs committed in the same pull request.
- **Every new rule becomes checkable.** Put it in `models.problems` (edits) or a test (code),
  so the next person can't break it silently.
- **A new kind of video gets a new type**: an entry in `MODELS`, a recipe in STYLE.md §8, a
  decision, and an example edit that passes the tests. Never a one-off edit.
- **All data lives in `data/`** (or wherever `$TOURO_DATA` points, see `src/touro_shorts/data.py`). Every
  path in a file or given to `touro-shorts` is inside it (`projects/<p>/in/...`); ffmpeg and file tools need `data/` in front.
- **Never commit raw clips (`in/`), renders (`out/`) or machine-specific paths.** The tests reject absolute paths.
- **Renders are versions** (`projects/<project>/out/<name>-v<n>.mp4`), never overwritten. Show the user which
  version you made. Deleting versions (`touro-shorts clean`), archiving (`touro-shorts archive`) and
  deleting raw clips in `in/` only happen when a user asks, in that order. Never put their
  Drive path in a committed file.
- **Product changes** (users, scope, principles, features) update PRODUCT.md and add a decision.
- **Verify visually:** extract frames from the render with ffmpeg and look at them before
  claiming an edit is done. Tests prove the pipeline works; only frames prove the edit looks right.
