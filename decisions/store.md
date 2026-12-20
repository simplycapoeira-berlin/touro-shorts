# Store decisions

Why the app keeps its data in one store, and how data moves into it.

## Why it works this way

- **One store, in medallion layers.** The app is pointed at one shared Drive folder (`store.py`):
  bronze (raw), silver (cut segments and each shoot's annotations), gold (renders, covers and the
  edit files that made them), archives and the job history. The repository holds code, docs and tests.
- **A folder is a store because it says so** (`store.json`), so a typo can't make one by accident.
- **Moving in is a copy** (`migrate`): verified like an archive, never overwriting a different file,
  and a local `data/` folder is left alone (git-ignored) for the user to delete after checking.
- **On Drive every look costs**, so reads are budgeted in looks (`tests/test_load.py`) and each file has one writer.

## Mistakes not to repeat

- **Two copies of the same clip or render** (`data/.../in/` and bronze, `out/` and gold): commands
  picked different copies and drifted apart.
- **One file written by every account** (`jobs.jsonl`) and **loading every tile at once** (10 s for a big Edits page).

## Log

Compacted 2026-12-20 (`git log -- decisions/` has the originals): on 2026-12-19 bkavlak asked for one
medallion store ("deprecate other type of data stores"), every command and tab moved into it, and `data/`
left the repository; edit files stay in gold and annotations in silver, not in git.

### 2026-12-20: Each account writes its own job log (bkavlak)

**Feedback:** "multiple users, for example, may need to deal with this drive, which is a shared drive. Let's figure out in those cases as well."

**Decision:** jobs go to `jobs/<who>@<computer>.jsonl`, one writer per file, since two accounts appending to one `jobs.jsonl` through Drive end in conflict copies and lost lines. The history merges every log, read from its end; an older store's `jobs.jsonl` is still read.

### 2026-12-20: Load tests count looks at the disk (bkavlak)

**Feedback:** "make some load tests with heavy activation … if users are moving from there and there, or the bronze layer are being refreshed"

**Decision:** `tests/test_load.py` holds budgets in looks, not seconds (on Drive each look can be a round trip): the app's state reads each annotation once (was once per project), the stamp lists folders and looks only at JSON files, `watch` sends a shoot that Drive syncs in as one update (at least every 10 s while it keeps changing) and carries the state, so the installed app starts no process per change. In the page, a tile loads its video only near the view: 40 projects of 20 versions drew in 0.2 s instead of 10 s.
