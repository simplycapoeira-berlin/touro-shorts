# touro-shorts: instructions for AI agents

The shared instructions for every AI coding agent (Claude Code, Codex, Cursor, Copilot, …).
An AI editing assistant for capoeira video editors; several people change it through agents and
everything meets on GitHub. [PRODUCT.md](PRODUCT.md) says what it is, [STYLE.md](STYLE.md) holds
every taste rule, and [decisions/](decisions/) says why, with the mistakes not to repeat.

## Skills: one per recurring job, in `.claude/skills/`; read it first (steps there, rules here)

- `projectify`: new footage in the inbox, or renaming a project or a move.
- `movement-videos`: a move's set of videos (steps, hook, fail) and their covers.
- `capoeira-shorts`: any single edit, new or revised, and feedback on a render.
- `ship-work`: before saying any work is done (show, commit, pull request, finish).
- `coding-principles`: before any code change.
- `sync-wall`: copy the app's Share list to the friends' wall (scheduled, or when asked).

## Where things live

Code, docs and tests are in git. Data never is: it lives in one store, a shared Drive folder in
medallion layers (layout in `src/touro_shorts/store.py`, reasons in
[decisions/store.md](decisions/store.md)). Bronze holds raw footage and the inbox, silver the cut
segments and annotations, gold the renders, covers and the edits that made them. The app is the
package `src/touro_shorts/` (`uv sync`, command `touro-shorts`), one module per area:

| Area | File | Change it when… |
|---|---|---|
| Text animation | `src/touro_shorts/cards.py` | the look or motion of text changes |
| Video types and edit rules | `src/touro_shorts/models.py` | a new type, edit field or rule |
| Cutting, joining, grading | `src/touro_shorts/timeline.py` | how clips become one timeline |
| Covers | `src/touro_shorts/thumbnail.py` | how the Instagram cover is chosen or laid out |
| Render versions | `src/touro_shorts/versions.py` | how renders are numbered, kept or cleaned |
| Store, layers, archives | `src/touro_shorts/store.py`, `layers.py`, `archive.py` | where data lives, moves or is archived |
| Annotations, review page | `src/touro_shorts/annotations.py`, `review.py` | what clips show, how users pick them |
| The app (studio) | `src/touro_shorts/studio.py`, `src/touro_shorts/web/` | how users talk to Claude and see versions |
| Commands | `src/touro_shorts/cli.py` | a new command; it only wires the modules together |
| Brand fonts | `src/touro_shorts/fonts/` | never, unless the brand changes (a decision) |
| Tests | `tests/` (`goldens/` frames, `features/` app scenarios) | every rule and behaviour |

## Rules that always apply

- **Branch and pull request.** `main` is protected; a pull request merges when up to date and green.
- **The checks are the hooks** in `.pre-commit-config.yaml` (`uv run pre-commit install` once; by
  hand `uv run pre-commit run --all-files`); CI runs the same. Red means stop and fix: never
  `--no-verify`, never weaken a check.
- **Each fact lives in one place.** Link instead of copying. `tests/test_docs.py` checks links,
  commands and line budgets; at a budget, cut duplication first. Lower a limit when you can, raise
  one only with a decision.
- **Every design or behaviour change** adds a Log entry to its area file in `decisions/` (template in
  `decisions/README.md`), keeps its summary true and updates STYLE.md, in the same pull request. Read its mistakes first.
- **Every new rule becomes checkable:** `models.problems` for edits, a test for code.
- **A new kind of video is a new type:** `MODELS`, a recipe in STYLE.md §8, a decision, an example
  edit that passes. Never a one-off edit.
- **The look is locked by reference frames** (`tests/test_goldens.py`): a decision first, then
  `UPDATE_GOLDENS=1 uv run pytest tests/test_goldens.py`, new PNGs in the same pull request.
- **Paths are relative to the store** (`bronze/<project>/...`); ffmpeg needs its folder in front.
  Never commit data, absolute paths or anyone's Drive path.
- **Renders are versions** (`gold/<project>/<name>-v<n>.mp4`), never overwritten; name the version.
  Cleaning, archiving and deleting raw clips happen only when a user asks, in that order.
- **Product changes** (users, scope, principles, features) update PRODUCT.md and add a decision.
- **Verify visually:** look at frames extracted from the render before calling an edit done.
