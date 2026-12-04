# Review page: browser previews, and every action updates only what it changed

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** pipeline

## Feedback

"The UI is pretty buggy in Firefox. After I click some filters, I cannot see videos. I'm not sure
when I click something it has effects. Please review all the actions in UI."

## Decision

- **Previews:** most iPhone clips are 4K/60 fps HEVC, which Firefox does not play, and a page of 4K
  players is heavy in any browser. `touro-shorts review` first makes a small H.264 copy of each clip
  (480 px wide, keyframe every 0.5 s, same timeline) in `out/previews/`, once per clip, and serves
  that. Edits and renders still use the original clips.
- **Videos let go:** a filter released none of the old videos, and Firefox keeps a paused download's
  connection open, so after a few filters every connection was taken: new videos stayed black and
  saves queued. Removed videos now drop their source, and video responses are small (512 KB).
- **One action, one card:** Keep, Reject, label and lesson changes rebuild only their card and keep
  its video, instead of reloading the whole page.
- **Feedback:** "Showing n of m" for every filter, a play/pause button on each video, the save status
  with the time of the last save, and a clear message when the server is not reachable.
- **Robust saves:** saves go out one at a time, files are written whole (a read never sees half a
  file), an emptied finger count keeps its number, and trimming no longer stops at the old end.
- Tested in headless Firefox (Marionette) and in the app's Chromium browser, on a copy of the files.
