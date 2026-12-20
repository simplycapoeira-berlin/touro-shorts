# Process decisions

Why the repo, the tools and the way people work together are set up as they are.
[AGENTS.md](../AGENTS.md) holds the rules; [PRODUCT.md](../PRODUCT.md) the product.

## Why it works this way

- **An app, not scripts:** package `src/touro_shorts/`, one command, one module per area (few clashes).
- **One short instruction file for every agent,** AGENTS.md (rules, layout, layers); each job's steps are a skill.
- **Tools, not instructions:** every check is a `.pre-commit-config.yaml` hook, run on each commit and in CI.
- **Features are scenarios** in Gherkin (`tests/features/`), played by simulated users in Playwright.
- **Each fact lives in one place.** Docs link, not copy; `tests/test_docs.py` checks links and budgets.
- **License CC BY 4.0**, knowingly; the fonts keep the OFL, the logos are excluded, footage never in.
- **All data in one folder,** the store (decisions/store.md); stored paths are relative, so it moves whole.
- **One project per movement,** a `<yymmdd>-<move>` folder with its edits, clips and renders (`sort`).
- **Look at footage before cutting:** the user keeps or rejects Claude's segments; rejections teach lessons.
- **The studio is Claude Code itself,** headless in this repo, so it follows the same skills and rules.
  Local only (127.0.0.1), JSON posts from its own origin; Claude runs only `touro-shorts`, ffmpeg and
  file edits. Two backends (local server, installed app), one step at a time, its own Back button.

## Mistakes not to repeat

- Copies of one fact drifted (field references, README examples, cut lengths): link to one place.
- A fixed port failed when another app held it: pages take any free port. No machine paths in the repo.
- The browser's own speech in the installed app failed without a word: the mic uses Claude's dictation, or hides.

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

### 2026-12-19: The app's own Back button, and the place kept (bkavlak)

**Feedback:** "when we get in somewhere we want to go back, for example, previously where we were"

**Decision:** Back retraces every move at the same scroll; Clips and Edits keep the open project.

### 2026-12-19: AGENTS.md stays short; the skills hold the steps (bkavlak)

**Feedback:** "if we squeeze skills into agents.md would it lead better results?" (no: it loads in every session)

**Decision:** AGENTS.md keeps rules, layout, layers and one line per skill (65→61 lines, a test checks the
list); each skill has Steps, Done when and Mistakes, to take new rules. This file's budget 75→82.

### 2026-12-20: The chat says when Claude is signed out; the mic uses Claude's dictation (bkavlak)

**Feedback:** "fix our Claude app inside the app. It does not work at all neither the chat nor the buttons like microphone"

**Decision:** The Mac's `claude` had lost its login, so every answer was an OAuth error: the chat now offers a
Sign in to Claude button (`touro-shorts login` runs `claude auth login`). The mic uses the `dictation` capability, else browser speech outside Claude, else hides and says why. Budget 82→90.
