# Store decisions

Why the app keeps its data in one store, and how data moves into it.

## Why it works this way

- **One store, in medallion layers.** The app is pointed at one shared Drive folder (`store.py`):
  bronze (raw), silver (cut segments and each shoot's annotations), gold (renders, covers and the
  edit files that made them), archives and the job history. The repository holds code, docs and tests.
- **A folder is a store because it says so** (`store.json`), so a typo can't make one by accident.
- **Moving in is a copy** (`migrate`): verified like an archive, never overwriting a different file,
  and a local `data/` folder is left alone (git-ignored) for the user to delete after checking.

## Mistakes not to repeat

- **Two copies of the same clip or render** (`data/.../in/` and bronze, `out/` and gold): commands
  picked different copies and drifted apart.

## Log

### 2026-12-19: one medallion store, edits and annotations in it too (bkavlak)

**Feedback:** "let's deprecate other type of data stores we have in the repository, and let's expect a
medallion architecture data store that is pointed to this app"

**Decision:** first step: `store <folder>` and `migrate`. Then every command moves to the store and
`data/` goes. The user chose to keep edit files (gold) and annotations (silver) in the store, not git.

### 2026-12-19: every command and app tab works in the store (bkavlak)

**Feedback:** "let's double check our features and they work with our new data store"

**Decision:** `push`, `collect` and `drive` are gone: clips sort into bronze, renders land in gold, the
phone drops into `bronze/inbox/`. `check` replaces CI's check of real edits; tests use `tests/store/`.

### 2026-12-19: data/ leaves the repository (bkavlak)

**Feedback:** the Mac's 273 files were migrated and verified, and the user chose to migrate now.

**Decision:** tracked `data/` is removed; every listing of shoots and edits skips the `manifest.json` that verified copies leave.
