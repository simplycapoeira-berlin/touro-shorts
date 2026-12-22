"""Thumbnails: the Instagram cover of a video. One real frame of the video's own move, cut and graded
exactly like the render, with the move's name card at rest in the brand fonts, placed where it
covers Touro least. Never a generated image: every pixel is footage or type
(decisions/style.md)."""

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from . import cards, data, models, timeline, versions

PEAK = 1.0  # a hook's peak sits ~1 s into its clip (STYLE.md §8)
FRAME = 1 / timeline.FPS  # one frame on, so the card is truly gone
WINDOW = 0.1  # s each side of the peak: the sharpest frame of the move at its peak (least motion blur)
GRID = (285, 1635)  # rows the profile grid shows (its 4:5 middle); the card must sit inside
GRID_PAD = 40
LOW = 4  # the body mask is computed at 1/4 size: enough to find Touro, fast
BODY = 40  # mean RGB difference from the empty gym that counts as Touro
MOVING = 16  # RGB spread over a card's life where someone moves
BUSIER = 0.15  # how much busier than the frame's usual column or row the performer's are
PAD = 24  # px of air kept between text and the performer
SEEN_FPS = 4  # frames a second looked at to keep cards off the performer
SAFE_BOTTOM = int(cards.H * 0.65)  # Instagram's caption and buttons cover the bottom ~35%
PLACE_STEP = 40  # px between the heights a card may take
MIN_SCALE = 0.45  # smaller than a shrunk card is unreadable: overlap instead
FAIL_CARD = "Not like this"  # the fail hook's card (STYLE.md §8)
NAMELESS = (
    'the cover needs the move\'s name: give the hook or outro clip a "text" (after a fail hook, the last step a "move")'
)
CARD = {"in": 0.0, "hit": 1.0, "out": 1e6}  # shown at `hit`: every letter landed, marker drawn, no drift


def subject(edit):
    """The clip that names the move (the outro, else the hook, else after a fail hook the last
    step), its name and its peak time."""
    clips = edit["clips"]
    clip = next((c for c in clips if c.get("outro")), clips[0])
    if clip.get("text") == FAIL_CARD:  # a cover never sells the wrong way (decisions/style.md)
        last = models.body(clips)[-1]
        name = last.get("move") and f"Like this: {last['move']}"  # the fail format's closing card
        return last, name, last["start"] + models.PEAK_LEAD
    return clip, clip.get("text"), clip.get("start", 0) + clip.get("kick_at", PEAK)


def moment(edit, length):
    """Seconds into the render that show what the video is about, for its poster on the Share wall:
    the hook move at its peak, or just after it the first moment no card hides it. `length` is the render's."""
    hook = edit["clips"][0]
    peak = hook.get("kick_at", PEAK / hook.get("speed", 1))  # kick_at is already render time
    shown = [(c["in"], cards.gone(c)) for c in models.edit_cards(edit)]
    after = sorted(end + FRAME for _, end in shown if end >= peak)
    free = [t for t in [peak, *after] if t < length and not any(a <= t <= b for a, b in shown)]
    return free[0] if free else peak


def frames(cut, brightness, scale=1, shadows=0):
    """Frames of a cut ({src, start, end}), cropped and graded by the render's own timeline."""
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "cut.mp4"
        timeline.assemble([cut], brightness, dst, shadows)
        return decoded(dst, scale)


def decoded(video, scale=1, fps=2):
    """A video's frames as RGB arrays; scaled down, `fps` a second (the empty gym: 2 do)."""
    w, h = cards.W // scale, cards.H // scale
    sample = [] if scale == 1 else ["-vf", f"fps={fps},scale={w}:{h}"]
    decode = ["ffmpeg", "-v", "error", "-i", str(video), *sample, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(decode, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def keep_clear(cut, shown):
    """Text keeps off an explanation, not off the art (decisions/style.md). Step cards get the place
    ("side", "top") and, only if no full-size place is clear, the "scale" that keeps them off where the
    performer moves while they show. Hook and closing cards (those that shrink or are kicked) stay big
    over the move; one that shrinks only picks the side whose small corner is clear of him.
    `cut` is the joined timeline, without cards."""
    seen = decoded(cut, LOW, SEEN_FPS)

    def body_between(start, end):
        on = seen[[k for k in range(len(seen)) if start <= k / SEEN_FPS <= end]]
        return performer(on) if len(on) > 1 else None

    for i, card in enumerate(shown):
        if "top" in card or "kick" in card and "shrink" not in card:
            continue
        if "shrink" in card:
            box = body_between(card["shrink"] + cards.SHRINK_SNAP, cards.gone(card))
            sides = [side for (side, top), b in places(card, i).items() if top == cards.TEXT_TOP]
            clear = [s for s in sides if box and not overlaps(box, shrunk(places(card, i)[s, cards.TEXT_TOP], s))]
            card["side"] = clear[0] if box and clear else sides[0]
        elif box := body_between(card["in"], cards.gone(card)):
            card["side"], card["top"], card["scale"] = clear_place(box, places(card, i))


def shrunk(box, side):
    """The card's box once snapped small into its top corner."""
    ax = cards.MARGIN_X if side == "left" else cards.W - cards.MARGIN_X
    x0, y0, x1, y1 = box
    k, ay = cards.SHRINK_TO, cards.TEXT_TOP
    return (ax + (x0 - ax) * k, ay + (y0 - ay) * k, ax + (x1 - ax) * k, ay + (y1 - ay) * k)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def performer(frames):
    """The box (x0, y0, x1, y1, full-size px) where someone moves across these small frames: the columns
    and rows that change more than the rest of the frame (camera shake moves everything a little)."""
    moving = frames.astype(np.int16).std(axis=0).mean(axis=2) > MOVING
    cols = np.flatnonzero(moving.mean(axis=0) > np.median(moving.mean(axis=0)) + BUSIER)
    if not len(cols):
        return None
    rows = np.flatnonzero(moving[:, cols].mean(axis=1) > np.median(moving.mean(axis=1)) + BUSIER)
    if not len(rows):
        return None
    return (LOW * cols[0] - PAD, LOW * rows[0] - PAD, LOW * (cols[-1] + 1) + PAD, LOW * (rows[-1] + 1) + PAD)


def places(card, index):
    """Where a card may stand {(side, top): its full-size box}: its own side first, then the other,
    from the top of the safe zone down to where Instagram's caption starts."""
    own = "left" if cards.compose(card, index)["side"] > 0 else "right"
    found = {}
    for side in [own, {"left": "right", "right": "left"}[own]]:
        placed = dict(card, side=side)
        layer = cards.overlay_card(
            Image.new("RGBA", (cards.W, cards.H)), cards.compose(placed, index), placed, card["hit"]
        )
        x0, y0, x1, y1 = layer.getbbox()
        for top in range(cards.TEXT_TOP, SAFE_BOTTOM - (y1 - y0), PLACE_STEP):
            found[side, top] = (x0, y0 + top - cards.TEXT_TOP, x1, y1 + top - cards.TEXT_TOP)
    return found


def clear_place(body, boxes):
    """(side, top, scale): the place where the card stays clear of the performer's box at the largest
    scale (it shrinks toward its own top corner); ties keep the earliest place, the card's own."""

    def fit(place):
        (side, top), (x0, _, x1, y1) = place, boxes[place]
        anchor = cards.MARGIN_X if side == "left" else cards.W - cards.MARGIN_X
        if top >= body[3] or y1 <= body[1]:
            return 1.0  # wholly above or below the performer
        beside = (body[0] - anchor) / (x1 - anchor) if side == "left" else (anchor - body[2]) / (anchor - x0)
        above = (body[1] - top) / (y1 - top)
        return min(1.0, max(beside, above, MIN_SCALE))

    best = max(boxes, key=fit)  # max keeps the first of equals
    return (*best, round(fit(best), 2))


def body(frame, empty):
    """Where Touro is: pixels that differ from the empty gym (the median frame of his whole clip)."""
    small = frame[::LOW, ::LOW].astype(np.int16)
    return np.abs(small - empty).mean(axis=2) > BODY


def sharpness(frame):
    """Variance of the Laplacian: high when edges are crisp, low when the move blurs."""
    g = frame.mean(axis=2)
    return float((g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).var())


def least_covered(mask, box):
    """Vertical offset for the card box (x0, y0, x1, y1) inside the grid that covers the fewest body pixels."""
    x0, y0, x1, y1 = (v // LOW for v in box)
    top, bottom = (GRID[0] + GRID_PAD) // LOW, (GRID[1] - GRID_PAD) // LOW
    rows = mask[:, x0:x1].sum(axis=1)
    offsets = range(top - y0, bottom - y1 + 1)
    return LOW * min(offsets, key=lambda d: rows[y0 + d : y1 + d].sum())


def part(clip, n):
    """What the frame picker calls a cut of the edit; `n` is its place in the video."""
    if clip.get("hook"):
        return "Hook"
    if clip.get("outro"):
        return "Full move"
    if clip.get("fun"):
        return "Fun"
    return f"Step {clip['count']}" if "count" in clip else clip.get("text", f"Part {n}")


def covers(project):
    """Print, as JSON, what the app's frame picker offers: each of the project's edits, newest first, with
    the frame its cover takes by itself and its cuts in play order, or the `problem` that stops a cover."""
    found = []
    for path in reversed(data.records(f"{data.edits(project)}/*.json")):
        edit = json.loads(path.read_text())
        entry = {"edit": data.rel(path), "title": Path(edit.get("output", path.name)).stem}
        problem = next(iter(models.problems(edit)), None)
        if not problem:
            clip, name, peak = subject(edit)
            parts = [
                {"part": part(c, n), **{k: c.get(k) for k in ("src", "start", "end")}}
                for n, c in enumerate(edit["clips"], 1)
            ]
            entry |= {"name": name, "src": clip["src"], "at": round(peak, 3), "parts": parts}
            problem = None if name else NAMELESS
        found.append(entry | ({"problem": problem} if problem else {}))
    print(json.dumps(found))


def frame_at(src, at, brightness, shadows=0):
    """The one frame of a clip nearest to `at`: what the user saw, never a sharper neighbour."""
    try:
        return frames({"src": src, "start": max(0, at - FRAME / 2), "end": at + 2 * FRAME}, brightness, 1, shadows)[0]
    except (subprocess.CalledProcessError, IndexError):  # an empty cut: ffmpeg finds no picture in it
        raise SystemExit(f"{Path(src).name} has no frame at {at:g} s: pick an earlier one") from None


def make(edit_path, at=None, src=None):
    """Write gold/<p>/<edit>-cover-v<n>.jpg. `at` (seconds) picks the frame yourself, in the named clip
    or in any other footage (`src`), as the app's frame picker does; by default it is the sharpest frame
    at the move's peak. Look at it before posting."""
    edit = models.load(edit_path)
    clip, name, peak = subject(edit)
    if not name:
        raise SystemExit(NAMELESS)
    grade, lift = edit.get("brightness", 0), edit.get("shadows", 0)
    src = src or clip["src"]
    empty = np.median(frames({"src": src, "start": 0}, grade, LOW), axis=0).astype(np.int16)
    if at is None:
        span = {"start": max(clip["start"], peak - WINDOW), "end": min(clip["end"], peak + WINDOW)}
        best = max(frames({"src": src, **span}, grade, 1, lift), key=sharpness)
    else:
        best = frame_at(src, float(at), grade, lift)

    card = {"text": name, **CARD}
    layer = cards.overlay_card(Image.new("RGBA", (cards.W, cards.H)), cards.compose(card, 0), card, CARD["hit"])
    placed = Image.new("RGBA", layer.size)
    placed.paste(layer, (0, least_covered(body(best, empty), layer.getbbox())))
    output = timeline.source(edit["output"])
    dst = versions.next_path(output.with_name(output.stem + "-cover.jpg"))
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(Image.fromarray(best).convert("RGBA"), placed).convert("RGB").save(dst, quality=92)
    print(dst)
    return dst
