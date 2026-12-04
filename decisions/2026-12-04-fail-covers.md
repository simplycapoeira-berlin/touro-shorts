# A fail video's cover shows the finished move

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** style

## Feedback

Covers of fail videos without an outro (queixada steps a, b, c, e; ginga mocks 1–3) came out as
"Not like this" over a crash. Asked to fix it: "Use the move's name."

## Decision

Extends [2026-12-04-thumbnails](2026-12-04-thumbnails.md), which falls back to the hook when there
is no outro. When that hook is the fail card ("Not like this"), the cover is the last step instead:
its frame at the move's peak (`start` + the 1.4 s peak lead) and "Like this: <its `move`>" as the name card, the fail format's closing words. The
last step is the take with the best landing, so it is the cleanest finished move in the video.
An outro still wins when there is one. The ginga mocks' last step got `"move": "ginga"` (checked on
its frames) so they have a name.
