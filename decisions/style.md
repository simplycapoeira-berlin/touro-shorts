# Style decisions

Why the shorts look the way they do. [STYLE.md](../STYLE.md) holds the rules themselves; this file
holds the reasons and the mistakes behind them.

## Why it looks this way

- **Brand type, plain.** Archivo and the website's colours. A card is a small tracked kicker over a
  poster-size key word, so its text needs two words or more. Exactly one yellow element: the
  highlight band that sweeps in on `hit`, as on the website. No blue, no underline, no other decoration.
- **Fast, because viewers swipe.** Viewers decide in 1–3 s, often muted: text from the first frame,
  readable ~0.6 s after `in`, ~2 s on screen, alternating left and right like call and response.
- **Text never blocks the move, but the move may remove the text.** Step cards stand where the
  performer isn't; hook cards may cross him, and a kick can knock them away (`kick`, `kick_at`). That payoff is worth
  waiting for: the owner chose a kick-off over delivering a card earlier.
- **Shrink instead of a gap.** A held card snaps small and stays, so the video is never text-free for long.
- **Hooks at real speed, mid-action.** The move peaks ~1 s in, then ~1 s of landing. A sequence hook
  may play slowed; an educational hook never is.
- **Covers are real frames.** Never generated or retouched: the sharpest frame within 0.1 s of the peak
  (or the one a user picks), graded like the render, its name card in the 4:5 grid where it covers Touro
  least. A fail video without an outro uses its last step and "Like this: <move>", never "Not like this".

## Mistakes not to repeat

- A slow fade-down shrink felt detached from the video; it snaps now. Nego "way too dark" beside his white clothes: brightness only darkens or washes out; lift `shadows`.
- Kick-drawn underlines ("unterschreiben") were removed; a test fails on any yellow below the band. Re-sweeping the highlight on a beat was too subtle to read. Long text-free stretches (14 s, then 4.4 s) and a slow lead-in before the hook lose viewers. An automatic "most attractive" frame search picked a bent-over landing; stay at the peak and look.
- One-word cards can't be drawn ("Like this: queixada"). A kick timed by eye knocked the card ~7 frames late; check the impact frame by frame (±2 frames).

## Log

Compacted on 2026-12-04 from 14 files; `git log -- decisions/` has the originals. New decisions go
below, oldest first, using the template in [README.md](README.md).

### 2026-12-22: Users pick a cover's frame in the app (bkavlak)

**Feedback:** "lets add a feature to silver layer where users could select the frame from the proposed videos so that we avoid so much ping pong here"
**Decision:** Clips has "Pick a cover frame" (Edits: "Pick another frame" on a cover): choose the video, step through its cuts or any footage of the project, and `thumbnail` makes the cover from that one frame, never a sharper neighbour. The picker plays the raw footage, not the render, whose cards would hide the body; the design stays the code's.

### 2026-12-22: Text keeps off an explanation, not off the art (bkavlak)
**Feedback:** "avoid texts overlapping with Nego" and then "it is not the case for a hook video ... we lost the artistic touches".
**Decision:** `thumbnail.keep_clear` moves step cards off where the performer moves, always full size (2026-12-24: smaller "looks bad"); hook and closing cards stay big over the move, and a shrinking one picks the side whose corner is clear of him.

### 2026-12-24: A long kicker shrinks to fit (bkavlak)
**Feedback:** rename to "descida basica troca negativa role": with rolê as the key word the kicker was 40% too wide, so rolê was dropped.
**Decision:** `cards.kicker_fit` shrinks only a kicker wider than the safe width, never below 36 px; shorter ones are unchanged (goldens pass).
