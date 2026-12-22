# Style decisions

Why the shorts look the way they do. [STYLE.md](../STYLE.md) holds the rules themselves; this file
holds the reasons and the mistakes behind them.

## Why it looks this way

- **Brand type, plain.** Archivo and the website's colours. A card is a small tracked kicker over a
  poster-size key word, so its text needs two words or more. Exactly one yellow element: the
  highlight band that sweeps in on `hit`, as on the website. No blue, no underline, no other decoration.
- **Fast, because viewers swipe.** The scroll decision happens in the first 1–3 s and many viewers
  start muted, so text is on screen from the first frame and readable ~0.6 s after `in`. Cards stay
  ~2 s. Cards alternate left and right, like call and response.
- **Text never blocks the move, but the move may remove the text.** Cards appear when the body is
  clear of their band, and a kick can knock them away (`kick`, `kick_at`). That payoff is worth
  waiting for: the owner chose a kick-off over delivering a card earlier.
- **Shrink instead of a gap.** A held card snaps small and stays, so the video is never text-free for long.
- **Hooks at real speed, mid-action.** The move peaks ~1 s in, then ~1 s of landing. A sequence hook
  may play slowed; an educational hook never is.
- **Covers are real frames.** Never generated or retouched: the sharpest frame within 0.1 s of the
  move's peak, graded like the render, with the move's name card at rest inside the 4:5 profile
  grid where it covers Touro least; or exactly the frame a user picks in the app. A fail video without
  an outro uses its last step and "Like this: <move>"; a cover never shows "Not like this".

## Mistakes not to repeat

- A slow fade-down shrink felt detached from the video; it snaps now.
- Kick-drawn underlines ("unterschreiben") were tried and removed; a test fails on any yellow below
  the band. Re-sweeping the highlight on a beat was too subtle to read.
- Long text-free stretches (14 s, then 4.4 s) and a slow lead-in before the hook lose viewers.
- An automatic "most attractive" frame search picked a bent-over landing; stay at the peak and look.
- A one-word card text (e.g. "queixada") can't be drawn; write "Like this: queixada".
- A kick timed by eye knocked the card ~7 frames late; check the impact frame by frame (±2 frames).

## Log

Compacted on 2026-12-04 from 14 files; `git log -- decisions/` has the originals. New decisions go
below, oldest first, using the template in [README.md](README.md).

### 2026-12-22: Users pick a cover's frame in the app (bkavlak)

**Feedback:** "lets add a feature to silver layer where users could select the frame from the proposed videos so that we avoid so much ping pong here"

**Decision:** Clips has "Pick a cover frame" (Edits: "Pick another frame" on a cover): choose the video, step through its cuts or any footage of the project, and `thumbnail` makes the cover from that one frame, never a sharper neighbour. The picker plays the raw footage, not the render, whose cards would hide the body; the design stays the code's.
