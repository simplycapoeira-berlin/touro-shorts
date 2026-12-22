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


def frames(cut, brightness, scale=1):
    """Frames of a cut ({src, start, end}), cropped and graded by the render's own timeline."""
    w, h = cards.W // scale, cards.H // scale
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "cut.mp4"
        timeline.assemble([cut], brightness, dst)
        fps = [] if scale == 1 else ["-vf", f"fps=2,scale={w}:{h}"]  # the empty gym: 2 frames a second do
        decode = ["ffmpeg", "-v", "error", "-i", str(dst), *fps, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        raw = subprocess.run(decode, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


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


def frame_at(src, at, brightness):
    """The one frame of a clip nearest to `at`: what the user saw, never a sharper neighbour."""
    try:
        return frames({"src": src, "start": max(0, at - FRAME / 2), "end": at + 2 * FRAME}, brightness)[0]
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
    grade = edit.get("brightness", 0)
    src = src or clip["src"]
    empty = np.median(frames({"src": src, "start": 0}, grade, LOW), axis=0).astype(np.int16)
    if at is None:
        span = {"start": max(clip["start"], peak - WINDOW), "end": min(clip["end"], peak + WINDOW)}
        best = max(frames({"src": src, **span}, grade), key=sharpness)
    else:
        best = frame_at(src, float(at), grade)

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
