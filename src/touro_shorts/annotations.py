"""Annotations: what each raw clip shows, reviewed by the user before any edit is cut.

`silver/annotations/<shoot>.json` lists segments of a shoot's clips. Claude labels them from frames; the
user keeps or rejects each one on the review page (`touro-shorts review`), trims it, and leaves
directions. A rejection reason can become a lesson in `silver/annotations/lessons.json`, shared by every
shoot: Claude reads the lessons before labelling the next shoot and flags matching shots up front
(`suggest`, `flags`), and the page counts how often the user agreed, so the lessons get better.
Every take can be rated 1-5 (`score`; Claude's guess is `estimate`) so the best takes are used first.
An edit that names its annotations may only cut inside kept segments.
"""

import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import cards
from . import data as folder  # `data` names an annotation file's contents here

# "" = not labelled yet; fun = Touro or Nego playing to the camera, found on a `sheet`, may close an edit
LABELS = ("", "count", "move", "fail", "reaction", "fun", "talk", "rest")
VERDICTS = (None, "keep", "reject")  # None = not reviewed yet
SEGMENT_KEYS = {
    "src",
    "start",
    "end",
    "label",
    "count",
    "move",
    "note",
    "flags",
    "suggest",
    "verdict",
    "reason",
    "score",
    "estimate",
    "project",
    "tags",
}
SCORES = (None, 1, 2, 3, 4, 5)  # take quality: score = the user's, estimate = Claude's; best takes first
LESSON_KEYS = {"rule", "example", "date"}
# Free tags users and Claude give segments, beyond the label. The list lives in the repository, so it is
# shared through git like code: a tag used for the first time joins it, and the pull request carries it.
TAGS = Path(__file__).with_name("tags.json")
TAG = r"[a-z0-9]+(-[a-z0-9]+)*"
LESSONS = "silver/annotations/lessons.json"  # shared by every shoot
CANDIDATE_LEAD, CANDIDATE_TAIL = 1.4, 1.3  # a candidate spans a motion peak like an educational move cut
SLACK = 0.05  # a cut may touch a segment's edge (times are rounded)
SHEET_COLS, SHEET_W, SHEET_H = 12, 120, 214  # one frame per second, a whole clip on one page


def load(path):
    return json.loads(folder.path(path).read_text())


def lessons():
    file = folder.path(LESSONS)
    return json.loads(file.read_text()) if file.exists() else []


def rows(items):
    """One item per line: annotation files stay readable and their diffs small."""
    return "[\n" + ",\n".join("  " + json.dumps(i, ensure_ascii=False) for i in items) + "\n]"


def save(path, data, learned):
    """Write a shoot's annotations and the lessons; tags used for the first time join the tag list,
    which it returns."""
    found = problems(data) + lesson_problems(learned)
    if found:
        raise ValueError("\n".join(found))
    head = json.dumps({k: v for k, v in data.items() if k != "segments"}, ensure_ascii=False)[:-1]
    write(folder.path(path), f'{head}, "segments": {rows(data["segments"])}}}\n')
    write(folder.path(LESSONS), rows(learned) + "\n")
    return learn_tags({t for s in data["segments"] for t in s.get("tags", [])})


def write(path, text):
    """Write whole or not at all: the review server reads these files while the page saves."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def problems(data):
    """Every broken rule of an annotation file, as readable messages."""
    found = [] if isinstance(data.get("shoot"), str) else ['an annotation file names its "shoot"']
    return found + [message for s in data.get("segments", []) for message in segment_problems(s)]


def segment_problems(s):
    checks = [
        (not set(s) - SEGMENT_KEYS, f"unknown segment keys {sorted(set(s) - SEGMENT_KEYS)} in {s}"),
        (
            isinstance(s.get("src"), str) and 0 <= s.get("start", -1) < s.get("end", -1),
            "a segment needs src and 0 <= start < end",
        ),
        (s.get("label", "") in LABELS, f"label must be one of {LABELS}"),
        (s.get("verdict") in VERDICTS and s.get("suggest") in VERDICTS, "verdict and suggest are keep or reject"),
        (
            s.get("score") in SCORES and s.get("estimate") in SCORES,
            "score and estimate rate the take 1 (poor) .. 5 (best)",
        ),
        (s.get("label") != "count" or isinstance(s.get("count"), int), "a count segment says which number Touro shows"),
        (
            isinstance(s.get("tags", []), list) and all(re.fullmatch(TAG, str(t)) for t in s.get("tags", [])),
            "tags are a list of words in lowercase with hyphens, e.g. clean-landing",
        ),
        (
            re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s.get("project", "x")),
            "a project is a folder name, e.g. queixada-com-martelo",
        ),
    ]
    return [f"{message}: {s}" for ok, message in checks if not ok]


def tag_list():
    """Every tag in use, with what it means: the app offers them, Claude reads them before annotating."""
    return json.loads(TAGS.read_text())


def tag_name(text):
    """A tag as typed ("Clean landing!") in the list's form ("clean-landing")."""
    return re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")


def learn_tags(tags):
    """Add tags used for the first time to the list; returns them."""
    known = tag_list()
    new = sorted(set(tags) - {t["tag"] for t in known})
    if new:
        grown = sorted(known + [{"tag": t, "meaning": ""} for t in new], key=lambda t: t["tag"])
        write(TAGS, rows(grown) + "\n")
    return new


def lesson_problems(learned):
    bad = [x for x in learned if not str(x.get("rule", "")).strip() or set(x) - LESSON_KEYS]
    return [f"a lesson is a rule sentence (rule, example, date): {x}" for x in bad]


def cut_problems(cuts, data):
    """Cuts outside kept segments: footage the user never approved (or rejected)."""
    kept = [s for s in data["segments"] if s.get("verdict") == "keep"]
    return [
        f"cut {c['src']} {c.get('start', 0)}-{c.get('end', 'end')} is not inside a kept annotation"
        for c in cuts
        if not any(
            s["src"] == c["src"] and s["start"] - SLACK <= c.get("start", 0) and c.get("end", 1e9) <= s["end"] + SLACK
            for s in kept
        )
    ]


def count_problems(steps, data):
    """The step numbers match Touro's fingers: each step's finger count is a kept "count" segment
    of its number, no move holds another count, and every count kept on the steps' takes has a step."""
    counts = [s for s in data["segments"] if s.get("label") == "count" and s.get("verdict") == "keep"]
    numbers = {c.get("count") for c in steps}
    found = [
        f'Touro counts {s["count"]} in {s["src"]} at {s["start"]}-{s["end"]}, but no step has "count": {s["count"]}'
        for s in counts
        if s["src"] in {c["src"] for c in steps} and s.get("count") not in numbers
    ]
    for clip in steps:
        same = [s for s in counts if s["src"] == clip["src"]]
        a, b = clip.get("intro", (None, None))
        if a is not None and not any(
            s.get("count") == clip.get("count") and s["start"] - SLACK <= a and b <= s["end"] + SLACK for s in same
        ):
            found.append(
                f"step {clip.get('count')}: its finger count {clip['intro']} is not a kept count of that number"
            )
        found += [
            f"step {clip.get('count')}: its move {clip['start']}-{clip['end']} holds Touro's count {s['count']}, "
            "so the card shows the wrong number: give that count its own step"
            for s in same
            if s["start"] < clip["end"] - SLACK and s["end"] > clip["start"] + SLACK
        ]
    return found


def add_candidates(data, src, peaks, length):
    """Unlabelled candidate segments around a clip's motion peaks (overlaps merged), where the file
    has no segment yet. Claude labels them from frames before the user reviews. A whole-clip note or
    one picked hook is no coverage: that left whole shoots unsegmented (Dec 8-18)."""
    have = [s for s in data["segments"] if s["src"] == src and not (s["start"] <= 0 and s["end"] >= length - 0.5)]
    spans = sorted((max(0.0, t - CANDIDATE_LEAD), min(length, t + CANDIDATE_TAIL)) for t in peaks)
    merged: list[list[float]] = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    new = [(a, b) for a, b in merged if not any(s["start"] < b and a < s["end"] for s in have)]
    data["segments"] += [{"src": src, "start": round(a, 1), "end": round(b, 1), "label": ""} for a, b in new]
    return len(new)


def sheet(src):
    """A timestamped sheet of a whole clip, one frame per second, in silver/sheets/<clip>.jpg. Claude
    reads it to label what every second shows: a fun moment to the camera is a small gesture that
    motion peaks don't tell apart from walking (decisions/pipeline.md), but frames do."""
    fit = f"scale={SHEET_W}:{SHEET_H}:force_original_aspect_ratio=decrease,pad={SHEET_W}:{SHEET_H}:-1:-1"
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(folder.path(src)), "-vf", f"fps=1,{fit}", "-f", "rawvideo"]
        + ["-pix_fmt", "rgb24", "-"],
        capture_output=True,
        check=True,
    ).stdout
    size = SHEET_W * SHEET_H * 3
    count = len(raw) // size
    page = Image.new("RGB", (SHEET_COLS * SHEET_W, -(-count // SHEET_COLS) * SHEET_H))
    draw, font = ImageDraw.Draw(page), ImageFont.truetype(str(cards.KICKER_FONT), 18)
    for i in range(count):
        x, y = i % SHEET_COLS * SHEET_W, i // SHEET_COLS * SHEET_H
        page.paste(Image.frombuffer("RGB", (SHEET_W, SHEET_H), raw[i * size : (i + 1) * size]), (x, y))
        draw.text((x + 4, y + 2), f"{i // 60}:{i % 60:02d}", font=font, fill=cards.MARK, stroke_width=2, stroke_fill=0)
    out = folder.path(f"silver/sheets/{Path(src).stem}.jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out, quality=85)
    return out
