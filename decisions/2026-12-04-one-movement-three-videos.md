# One movement, three videos

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** video-type

## Feedback

"We basically have a generic movement (Esquiva na cadeira, Queixada com martelo, Armada) and we
have different types of videos: sometimes hook, 5 steps, hook; sometimes fail, 'Not like this',
Touro showing a gesture, then 5 steps; sometimes just the hook. This should be our overall strategy
on how we create different videos from one move." Answers: the hook video is the one best take;
the fail video also ends on the full move; every movement gets all three by default.

## Decision

A project is one movement. From its shoot Claude makes three `educational` videos (STYLE.md §8):

- **steps:** hook → counted steps → the full move (`outro`, may repeat the hook take).
- **fail:** "Not like this" fail hook + Touro's gesture → counted steps → the full move.
- **hook:** the one best take of the full move alone, with its name card and kick.

No new type: all three are shapes the `educational` recipe already renders, so the look stays the
same across them. New rule: a hook-only video must name its move (hook `text`), otherwise its card
would read "In 0 steps". Example: `projects/queixada-com-martelo/261204-queixada-com-martelo-hook.json`.
A fail video needs wrong takes in the footage; when a shoot has none, ask for them or skip it.
