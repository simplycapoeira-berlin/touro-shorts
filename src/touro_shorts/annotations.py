"""Annotations: what each raw clip shows, reviewed by the user before any edit is cut.

`annotations/<shoot>.json` lists segments of a shoot's clips. Claude labels them from frames; the
user keeps or rejects each one on the review page (`touro-shorts review`), trims it, and leaves
directions. A rejection reason can become a lesson in `annotations/lessons.json`, shared by every
shoot: Claude reads the lessons before labelling the next shoot and flags matching shots up front
(`suggest`, `flags`), and the page counts how often the user agreed, so the lessons get better.
Every take can be rated 1-5 (`score`; Claude's guess is `estimate`) so the best takes are used first.
An edit that names its annotations may only cut inside kept segments.
"""

import json
import re

from . import data as folder  # `data` names an annotation file's contents here

LABELS = ("", "count", "move", "fail", "reaction", "talk", "rest")  # "" = not labelled yet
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
}
SCORES = (None, 1, 2, 3, 4, 5)  # take quality: score = the user's, estimate = Claude's; best takes first
LESSON_KEYS = {"rule", "example", "date"}
LESSONS = "annotations/lessons.json"  # shared by every shoot
CANDIDATE_LEAD, CANDIDATE_TAIL = 1.4, 1.3  # a candidate spans a motion peak like an educational move cut
SLACK = 0.05  # a cut may touch a segment's edge (times are rounded)


def load(path):
    return json.loads(folder.path(path).read_text())


def lessons():
    file = folder.path(LESSONS)
    return json.loads(file.read_text()) if file.exists() else []


def rows(items):
    """One item per line: annotation files stay readable and their diffs small."""
    return "[\n" + ",\n".join("  " + json.dumps(i, ensure_ascii=False) for i in items) + "\n]"


def save(path, data, learned):
    found = problems(data) + lesson_problems(learned)
    if found:
        raise ValueError("\n".join(found))
    head = json.dumps({k: v for k, v in data.items() if k != "segments"}, ensure_ascii=False)[:-1]
    write(folder.path(path), f'{head}, "segments": {rows(data["segments"])}}}\n')
    write(folder.path(LESSONS), rows(learned) + "\n")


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
            re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s.get("project", "x")),
            "a project is a folder name, e.g. queixada-com-martelo",
        ),
    ]
    return [f"{message}: {s}" for ok, message in checks if not ok]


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
    """Unlabelled candidate segments around a clip's motion peaks (overlaps merged), for a clip
    the file doesn't cover yet. Claude labels them from frames before the user reviews."""
    if any(s["src"] == src for s in data["segments"]):
        return 0
    spans = sorted((max(0.0, t - CANDIDATE_LEAD), min(length, t + CANDIDATE_TAIL)) for t in peaks)
    merged: list[list[float]] = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    data["segments"] += [{"src": src, "start": round(a, 1), "end": round(b, 1), "label": ""} for a, b in merged]
    return len(merged)
