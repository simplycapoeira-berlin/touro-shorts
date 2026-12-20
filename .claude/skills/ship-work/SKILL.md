---
name: ship-work
description: Hand finished work over - show the user the renders (their data is already in the store), commit only your own code and docs on a branch and open a pull request; finish (clean, archive) only on request. Use after an edit, a projectify or a code change, before saying it is done.
---

# Ship work

Several sessions work in the same checkout at once, and everything meets on GitHub
(rules in AGENTS.md). This is how each piece of work leaves a session.

## Steps

1. **Show the result.** Every render by its version (`gold/<p>/<name>-v<n>.mp4` in the store),
   its length, one line per change. Attach it when under the chat limit (20 MB); otherwise give
   its path on the editing computer and attach a cover or a frame sheet. Say what you checked on
   frames, and what you did not.
2. **Find what is yours.** `git status`: other sessions' uncommitted work may be in the same
   checkout. Never commit, revert or reformat it. A file holding both? Say so and ask.
3. **Ask** before committing, pushing or opening a pull request, unless the user already said so.
4. **Branch** from up-to-date `main` (`git fetch origin main`), or the open pull request's branch
   when the work belongs to it.
5. **Stage files by name:** code, tests, docs. Edits, annotations, clips and renders live in the
   store, never in git, and nor do absolute paths. The hooks run on commit; never skip them.
6. **Open the pull request** with the repository's template filled in: what changed, renders by
   version, what is left; design or behaviour changes carry their decision entry. Report the
   link and leave the merge to the user.

## Finish (only when the user asks, in this order)

1. "Keep this one": `uv run touro-shorts clean gold/<p>/edits/<file>.json [n]`. Say which files it
   deletes before you run it.
2. `uv run touro-shorts archive <name> <layer|all> <project or yymmdd-yymmdd> plan`, show the count,
   then run it without `plan`; add `remove` only when the user asks to free the layer.
3. Delete raw clips only on an explicit request, and only after the archive succeeded.

## Done when

The user has seen every version, the pull request link is reported (or they said not to commit),
and anything left uncommitted is named.

## Mistakes not to repeat

- Work left uncommitted in the shared checkout was picked up by the next session's rename.
  Ship each piece of work when it is done, or tell the user what is still uncommitted.
- A 33-42 MB render could not be attached: send its path, and a frame sheet to look at here.
