# Archive decisions: why finished work is stored the way it is

## Why it works this way

- **Archives live in the store** (`archive/<name>/<layer>/<project>/`): `archive <name> <layer|all>`
  picks projects by name or shoot-date range, previews with `plan`, and frees a layer only with `remove`.
- **Every copy is verified** (sha256, in `manifest.json`). Identical files are skipped; a different
  file under the same name stops the run.
- **Shoot dates pick, not file dates:** the date at the front of a project's name never changes, unlike
  file times that Drive sync rewrites.
- **Finishing happens only when a user asks, in order:** `clean`, then `archive`, then `remove`.

## Mistakes not to repeat
- **An archive outside the store** (`archive <edit> <folder>`): a second place to keep track of.

## Log

Compacted 2026-12-04; `git log -- decisions/` has the original. Template in [README.md](README.md).

### 2026-12-19: archive layers by project or shoot date into named archives (bkavlak)

**Feedback:** "archive different layers … depending on time filter they give or projects they give"

**Decision:** `archive <name> <layer|all> [project|yymmdd-yymmdd] [plan] [remove]`, also in the Jobs tab.
