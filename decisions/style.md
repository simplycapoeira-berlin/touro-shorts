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
- **Shrink instead of a gap.** A held card snaps small (0.35 s spring, to 45%, into its corner) and
  stays until it's swapped or kicked, so the video never goes text-free for long.
- **Beats pop.** On a kick or big move (`beats`) the card pops 12% for 0.3 s. Nothing else happens on a beat.
- **Hooks at real speed, mid-action.** The move peaks ~1 s in, then ~1 s of landing. A sequence hook
  may play slowed; an educational hook never is.
- **A little darker.** Footage is graded `brightness` −0.05 before the text is drawn.
- **Covers are real frames.** Never generated or retouched: the sharpest frame within 0.1 s of the
  move's peak, graded like the render, with the move's name card at rest inside the 4:5 profile
  grid where it covers Touro least. `t` picks another moment. A fail video without an outro uses
  its last step and "Like this: <move>"; a cover never shows "Not like this".

## Mistakes not to repeat

- A slow fade-down shrink felt detached from the video; it snaps now.
- Kick-drawn underlines ("unterschreiben") were tried and removed; a test fails on any yellow below
  the band. Re-sweeping the highlight on a beat was too subtle to read.
- Long text-free stretches (14 s, then 4.4 s) were rejected; keep gaps under ~1 s.
- A slow lead-in before the hook loses viewers; start while Touro is already moving.
- An automatic "most attractive" frame search picked a bent-over landing; stay at the peak and look.
- A one-word card text (e.g. "queixada") can't be drawn; write "Like this: queixada".
- A kick timed by eye knocked the card ~7 frames late; check the impact frame by frame (±2 frames).

## Log

Compacted on 2026-12-04 from 14 files (v1–v8, hook research, playful text, real-speed hook,
plain type, thumbnails, fail covers); `git log -- decisions/` has the originals. New decisions go
below, oldest first, using the template in [README.md](README.md).
