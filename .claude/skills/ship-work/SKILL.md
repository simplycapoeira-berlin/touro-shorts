---
name: ship-work
description: Hand finished work over - show the user the renders (their data is already in the store), commit only your own code and docs on a branch and open a pull request; finish (clean, archive) only on request. Use after an edit, a projectify or a code change, before saying it is done.
---

# Ship work

Several sessions work in the same checkout at once, and everything meets on GitHub
(AGENTS.md has the rules). This is how each piece of work leaves a session.

## Show the result

- Name every render by its version (`gold/<p>/<name>-v<n>.mp4` in the store), its length, and
  one line per change. Attach it when it is small enough to send (chat limit 20 MB); otherwise
  give its path on the editing computer. Attach a cover or a frame sheet instead when useful.
- Say what you checked on frames, and what you did not.

## Commit only what is yours

1. `git status`: other sessions' uncommitted work may be in the same checkout (renames,
   annotations, other edits). Never commit, revert or reformat it. If a file holds both
   (an annotation file with someone's rename and your segments), say so and ask.
2. Ask the user before committing, pushing or opening a pull request, unless they already said so.
3. A new branch from up-to-date `main` (`git fetch origin main`), or the open pull request's
   branch when the work belongs to it (a project already in that pull request).
4. Stage files by name: code, tests, docs. Edits, annotations, clips and renders live in the store,
   never in git, and nor do absolute paths. The hooks run on commit; never skip them.
5. Push and open the pull request with the repository's template filled in: what changed, the
   renders by version, what is left. Design or behaviour changes carry their decision entry.
6. Report the link. Leave the pull request for the user to merge.

## Finish (only when the user asks, in this order)

1. "Keep this one": `uv run touro-shorts clean gold/<p>/edits/<file>.json [n]`. Say which files it
   deletes before you run it.
2. `uv run touro-shorts archive <name> <layer|all> <project or yymmdd-yymmdd> plan`, show the count,
   then run it without `plan`; add `remove` only when the user asks to free the layer.
3. Delete raw clips only on an explicit request, and only after the archive succeeded.

## Mistakes not to repeat

- Work left uncommitted in the shared checkout was picked up by the next session's rename.
  Ship each piece of work when it is done, or tell the user what is still uncommitted.
- A 33-42 MB render could not be attached: send its path, and a frame sheet to look at here.
