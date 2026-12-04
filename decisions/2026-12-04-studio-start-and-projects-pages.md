# The studio opens on Start (projectify the inbox), then Projects

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** process

## Feedback

"The landing page … should have first a button that will basically go to the input folder and
projectify different inputs, analyzing them, categorizing them with the target goals. Then we
should have another page that basically show us all projects, and the user could basically jump
between projects."

## Decision

- **Two pages, in the URL.** `#start` is the landing page; `#projects` shows every project as a
  card (cover, edits, renders) and `#project-<name>` one project (a plain name, because a claude.ai artifact passes no `/` in its hash), with the project list on the
  left to jump between them. Back and forward work. The chat stays on the right of both.
- **Projectify is one button that asks Claude**, not new code: grouping clips needs eyes on the
  frames, and the chat already has them. It asks Claude to say what every inbox clip shows, group
  the usable ones by the video they serve (an existing project or a new one named after the move),
  give each group its goal (video type and what it shows), annotate them as today's shoot with each
  segment tagged, and wait for an OK before `touro-shorts sort` moves anything.
- **Same page in both places.** Only `views.js`, `studio.js` and the page's HTML/CSS change, so the
  local studio and the installed artifact app get both pages; the backends are untouched.
