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
  Every clip is cut into labelled segments (moves, counts, fails, wags, rest), never one note per clip.
- **Claude is asked in the user's own project, not in the app:** the app's buttons copy the request to paste there.
  The studio is local only (127.0.0.1), takes JSON posts from its own origin and runs only its few steps.
  Two backends (local server, installed app), one step at a time, its own Back button.
- **The project panel shows a title,** the folder name as its ID, state, sharing, dates and counts; the open
  project stays open across every tab. Width and order are kept per computer, a filter never is.
- **A save lands where the user looked or not at all:** it names the segment as seen, checks, cuts, then
  writes; the review page sends the file's version. Every card says if it is in effect for edits.

## Mistakes not to repeat

- Copies of one fact drifted (field references, README examples, cut lengths): link to one place.
- Dec 8-18 clips got only a note each (`annotate` skipped any clip with one), so edits picked from nothing.
- A fixed port failed when another app held it: pages take any free port. No machine paths in the repo.
- **A chat inside the app** (headless `claude -p`: fixed tools, no project memory or threads, its own sign-in, a mic)
  answered worse than Claude itself.
- Saves by index and whole-file saves (review page) silently landed on, or undid, someone else's change.

## Log

Compacted on 2026-12-04 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

- 2026-12-04, all data in one folder (project owner): `projects/`, `annotations/`, `in/`, `out/` together.
- 2026-12-09, the installed app wears the Verein logo (`web/logo.png`, not under the repo's license).
- 2026-12-19, folders start with their shoot date, `<yymmdd>-<move>` (project owner).
- 2026-12-19, recurring jobs become skills: `projectify`, `movement-videos`, `ship-work` (project owner).
- 2026-12-19, every tab, switch and control has a Gherkin scenario; an older folder still draws (bkavlak).
- 2026-12-19, the app's own Back button returns to the same place and scroll (bkavlak).
- 2026-12-19, AGENTS.md keeps rules and layout, it loads every session; skills hold the steps (bkavlak).

### 2026-12-20: Every failure says why, in a red box (bkavlak)

**Feedback:** "users try to click the clips to open. It does not show, there is no effect at all … be very explicit"

**Decision:** Raw and big clips play from a small `preview` (whole 4K reads failed silently); errors show in red.

### 2026-12-20: Every clip gets segments, not a note (bkavlak)

**Feedback:** "You're not annotating videos well. In silver layer, we said that we will annotate clips"

**Decision:** `annotate` adds candidates to a clip that has only a whole-clip note or a few picks, never
over a kept segment. All 73 Dec 8-18 candidates were labelled from 5 fps frames, for review in Clips.

### 2026-12-20: Silver edits are visible, checked and picked on the clip (bkavlak)

**Feedback:** "I don't know whether the latest saves I do for clips is in effect … Currently it's just text"; "please also show annotations we assign to the clips"

**Decision:** each Clips card shows its annotations, whether it is in effect, and a timeline with two handles (drag or arrow keys) over the clip's video; a change is a draft until Save, which says what it did. `segment` takes the segment as seen, refuses stale or too-long saves, cuts before it writes, and changes nothing on a repeat.

### 2026-12-21: Users label and tag segments; the tag list lives in the repository (bkavlak)

**Feedback:** "annotations are more like tags and dynamically grown … keeps these lists also in the repository so that we can update our collaborated code source"

**Decision:** a segment has its fixed `label` (rules depend on it) plus free `tags`, set on its Clips card or by `tag`. Tags come from `src/touro_shorts/tags.json`; a new one joins it on save (`annotations.save`), so the pull request that ships the work carries the grown list, and Claude annotates from it.

### 2026-12-21: A richer project panel, sized by its edge (bkavlak)

**Feedback:** "better metadata about the project, the state … whether a video is shared already … filter them, sort them … adjust the size of that panel"

**Decision:** `web/panel.js` reads the title from the folder name (`SPELLED` restores accents) and sharing from the Share list. The date is the shoot's: Drive says every project was created the day it was copied in. `state` gains `changed`, its newest file.

### 2026-12-22: No chat in the app (bkavlak)

**Feedback:** "I dont get the same performance from this chat as I do in Claude … let's close here and users will make feedback through Claude project directly"

**Decision:** the chat, its mic and sign-in, and the commands behind them are gone; the work area gets the space. `web/ask.js` copies.

### 2026-12-22: Every project has a picture (bkavlak)

**Feedback:** "let's generate a thumbnail for each project if not exist and then display them here"

**Decision:** without a cover, `pictures.py` takes a frame of the newest render, else a kept segment, else a raw clip, into `silver/previews/`. It is no cover, so it stays out of gold and Share.
