# Instagram covers from a real frame, never generated

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** style

## Feedback

"Make a feature to add a nice thumbnail for our Instagram account, having the same font, name of the
move, and a nice and clean, attractive image from the video. We should never generate an image."

## Decision

`touro-shorts thumbnail <edit> [t]` writes `projects/<p>/out/<edit>-cover-v<n>.jpg` (versioned, like renders).

- **Image:** one frame of the clip that names the move (the outro, else the hook), cut and graded by
  the render's own timeline, so it matches the video. Never generated or retouched: every pixel is
  footage or type. By default it is the sharpest frame within 0.1 s of the move's peak (`kick_at`, else
  1 s in). Picking "attractive" automatically isn't reliable (a wider search picked a bent-over landing),
  so `t` (seconds in that clip) chooses the moment; Claude looks at the cover before showing it.
- **Text:** the move's name card at rest (kicker + key word + yellow marker), never "Not like this".
- **Placement:** the profile grid shows only the 4:5 middle (rows 285–1635), so the card stays inside
  it. Within that, it goes to the height that covers Touro least: Touro is found as what differs from
  the empty gym, the median frame of his whole clip.
