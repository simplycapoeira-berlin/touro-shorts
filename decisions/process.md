# Process decisions

Why the repo, the tools and the way people work together are set up as they are.
[AGENTS.md](../AGENTS.md) holds the rules; [PRODUCT.md](../PRODUCT.md) the product.

## Why it works this way

- **An app, not scripts.** The package `src/touro_shorts/`, one command `touro-shorts`, one module per
  area, so people rarely touch the same file. `models.load` lists every broken rule of an edit at once.
- **One short instruction file for every agent,** AGENTS.md (rules, layout, layers); each job's steps are a skill.
- **Tools, not instructions.** Every check is a hook in `.pre-commit-config.yaml` (ruff, format, mypy,
  vulture, pytest), run on every commit and in CI; `main` takes pull requests only, `checks` green.
- **Features are scenarios** in Gherkin (`tests/features/`), played by simulated users in Playwright.
- **Each fact lives in one place.** Docs link, not copy; `tests/test_docs.py` checks links and budgets.
- **License CC BY 4.0**, knowingly; the fonts keep the OFL, the logos are excluded, footage never in.
- **All data in one folder,** the store (decisions/store.md); stored paths are relative, so it moves whole.
- **One project per movement, in a `<yymmdd>-<move>` folder** (listed in shoot order) with its edits,
  raw clips and renders. New footage lands in the inbox; Claude tags segments, `sort` moves the clips.
- **Look at footage before cutting.** `annotate` proposes segments, Claude labels them, the user keeps
  or rejects them on the review page; "avoid this" reasons become lessons for the next shoot.
- **The studio is Claude Code itself,** headless in this repo, so it follows the same skills and rules.
  Local only (127.0.0.1), posts only JSON from its own origin; Claude runs only `touro-shorts`, ffmpeg
  and file edits; uploads never overwrite a clip. ES modules, two backends (local server, installed
  claude.ai app), one step at a time; Projectify waits for an OK before `sort`. Its icon is the logo.

## Mistakes not to repeat

- Copies of the same fact drifted (three field references, README examples that failed
  validation, two different cut lengths): link to one place and let the tests check it.
- A fixed port failed when another app held it: pages take any free port. No machine paths in the repo.

## Log

Compacted on 2026-12-04 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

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

### 2026-12-19: The app's features are Gherkin scenarios for simulated users (bkavlak)

**Feedback:** "test actions with simulated users with playwright with mock data and detect bugs then fix"

**Decision:** 79 scenarios. Fixed: search lost focus, stale silver, a silent chat, a double press cut twice.

### 2026-12-19: Every tab switch and control is a scenario; an older folder still draws (bkavlak)

**Feedback:** "if I go from gold to silver, I still see gold … Let's be more rigorous on testing clicks"

**Decision:** an older touro-shorts folder (no silver yet) made Clips fail and left Edits standing; the
page now fills in what it lacks and asks for a git pull. Enter on a Share card no longer saves its form.

### 2026-12-19: AGENTS.md stays short; the skills hold the steps (bkavlak)

**Feedback:** "if we squeeze skills into agents.md would it lead better results?" (no: it loads in every session)

**Decision:** AGENTS.md keeps rules, layout, layers and one line per skill (65→61 lines, a test checks the
list); each skill has Steps, Done when and Mistakes, to take new rules. This file's budget 75→82.
