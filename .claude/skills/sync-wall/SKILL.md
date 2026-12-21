---
name: sync-wall
description: Copy the editing app's Share list to the friends' wall, so friends see what was shared, published or unshared. Use on the scheduled sync, or when someone asks to update the friends' wall.
---

# Sync the friends' wall

The app (artifact `0886c70e-b43e-4166-a4f4-31db3706d410`) keeps the Share list in its database,
collection `videos`, and is the only place it is edited. The friends' wall (artifact
`9472d5f2-cdcd-45cb-9252-e55e0689bd9e`) shows a copy, since two artifacts can't share data and the app
can't be shared by invitation ([decisions/sharing.md](../../../decisions/sharing.md)). Never write to the
app's list here; the wall's list is only ever this copy.

## Steps

1. List both: `db_list` with `as_file: true`, collection `videos`, once per artifact.
2. Plan: `python3 -I .claude/skills/sync-wall/plan.py <app list file> <wall list file>`. It prints JSON:
   `copy` (the app's poster ids the wall lacks), `write` (documents to set, each with its path, the
   wall's `ifVersion` if any, and its data, whose `thumb` may still be an app id) and `delete` (paths
   with `ifVersion`). Each wall document keeps `from`: the app poster id its `thumb` was copied from.
3. Posters: `copy_asset` from the app to the wall, at most 10 ids a call. In each `write`, replace a
   `thumb` that is an app id with the `opaque_id` it was copied as.
4. Write: `db_write` on the wall, at most 50 ops a call, one call at a time, 2 seconds apart. A
   refused version means someone changed it meanwhile: list again and plan again, once.
5. Say what changed in one line (added, updated, removed), or nothing when the plan was empty.
