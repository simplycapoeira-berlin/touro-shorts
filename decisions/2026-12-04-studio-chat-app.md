# The studio: one chat-first page for the whole job

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** process

## Feedback

"A full AI-ready video editing app where users mostly speak to you … they don't need to click that
much. You provide nice alternatives, you provide mistakes, you classify the given inputs nicely, try
to guess users' intention, and also validate with users." Both local and maybe cloud.

## Decision

`touro-shorts studio` opens one local page: projects and their versions on the left and middle, a
chat with Claude on the right, clips dropped anywhere land in `in/`, and a mic button lets users talk
(the browser's own speech recognition, where it has one).

- **The chat is Claude Code itself**, run headless in this repo (`claude -p`, resumed per server).
  So it follows the same skills, rules, lessons and decisions as every other session, and the page
  holds no editing logic of its own. The studio brief tells it to classify new clips, guess the
  intent, offer 2–3 alternatives, flag mistakes and ask before it cuts.
- **Designed twice.** A separate JS app (React, a build step, its own API to the Anthropic models)
  was the other option. It would duplicate the editing rules outside the skill and need its own
  keys; one HTML file on the existing review server reuses everything.
- **Safety.** It listens on 127.0.0.1 only. Posts must be JSON from the page's own origin, so
  another website can't drive the chat. Claude may run only `touro-shorts`, ffmpeg/ffprobe, `ls`
  and `mkdir`, and edit files; no git, no `rm`. Uploads never overwrite a clip.
- **Not yet:** the cloud. Footage and ffmpeg live on the editor's computer, so a cloud page would
  only show renders and collect feedback. It is the next step, not part of this one.

Research (Dec 2026): chat-based editors (ChatCut, Descript Underlord, Kapwing, Riverside, Captions)
are general-purpose; martial-arts apps coach technique or make generic highlight reels. None knows
capoeira, a brand, or turns a rejection into a lesson. That is where this studio is different.
