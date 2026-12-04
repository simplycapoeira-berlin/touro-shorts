# One folder per project: edits, clips and renders together

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** process

## Feedback

"We should rather do project by project. We should put input and output under same project, and we
should classify given videos under these projects so that we have better bounded context for each
project." Clips should live inside each project; the user checks on the review page which clips go
where, and the page filters by project.

## Decision

- `projects/<name>/` holds a video's edits (committed), its raw clips `in/` and its renders `out/`
  (both git-ignored). `edits/` and `out/<project>/` are gone; `in/` is now only the inbox for new
  footage that has no project yet (e.g. the back flip takes).
- Annotation segments carry a `project` tag (a folder name). Claude tags them; the review page shows
  and edits the tag and filters by it. `touro-shorts sort <annotations>` moves every tagged inbox clip
  into its project and rewrites its path in the annotation and edit files. A clip two projects need
  lives in the first; the other's edits point to it. Rejected segments don't move clips.
- Previews stay in `out/previews/`: they belong to the shoot's review, not to one project.

Also on 2026-12-04, from review feedback:
- The pressed Keep/Reject button reads "✓ Kept · undo" / "✗ Rejected · undo": a second click on Keep
  had silently un-kept 14 takes the user only meant to confirm.
- A step trimmed shorter than its card's move beat beats as the card leaves (instead of the edit being
  rejected), so the user's trims on the review page always render.
