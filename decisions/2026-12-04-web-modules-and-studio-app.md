# Web pages as modules, and the studio as a desktop app

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** process

## Feedback

"Let's make our HTML code and etc. also in a nice modularized way … professional software. And
let's also please a mirror artifact that basically will interact with local data."

## Decision

- **One folder, one job per file.** Every page lives in `src/touro_shorts/web/`: its HTML, its CSS
  and its JS as ES modules, no build step. `base.css` holds the brand tokens every page shares;
  `dom.js` the DOM helpers. The studio is split into `studio.js` (wiring), `views.js` (what is
  shown), `chat.js` (the conversation and mic) and one backend module per place it runs. Both
  servers serve these files by bare name only (`Review.page`).
- **One page, two backends with the same five calls** (`state`, `media`, `chat`, `upload`,
  `review`). `local.js` talks to `touro-shorts studio` over HTTP. `desktop.js` runs when the same
  files are published as a claude.ai artifact and installed as an app from the Claude desktop app.
- **Why an installed app for the mirror.** An artifact page on claude.ai can't reach 127.0.0.1
  (its security policy blocks other hosts), so a plain cloud page can't see local clips. Installed,
  the artifact may read files and run commands. So `desktop.js` runs the same `touro-shorts state`
  and `touro-shorts chat` commands the server uses, and the chat's rules stay in `studio.py` only.
  It asks once where the repo is; no path is committed.
- **Same safety on both pages.** The review page now also refuses posts that aren't JSON from its
  own origin. In the app, uploads follow the server's rules: accepted types, never over a clip.
- **Limit.** The app reads a video into memory to play it, one at a time, and doesn't play files
  over 600 MB. The local studio streams everything.
