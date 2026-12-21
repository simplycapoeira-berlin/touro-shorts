"""Silver: the clipped, annotated pieces of a project's raw footage.

Every kept segment tagged with the project (silver/annotations/<shoot>.json) is cut from its bronze clip
into silver/<project>/<clip>-<start>-<end>.mp4, small enough to scrub on any device, and listed in
silver/<project>/segments.json with its label, move, note and score. Users change a segment's
seconds or verdict in the app (`segment`); the project's silver is then cut again, and pieces no
segment names any more are removed, since silver is always derived from bronze and the annotations.
"""

import json
import subprocess
import sys
from pathlib import Path

from . import annotations, data, timeline

HEIGHT = 1280  # pieces are previews of the footage, not sources for renders: cuts read the raw clip


def by_project():
    """Every shoot's segments, grouped by project, each with where it is stored (shoot, index): the
    annotations are read once, however many projects ask (the app asks for all of them)."""
    found = {}
    for file in data.records(f"{data.LABELS}/*.json"):
        if file.stem == "lessons":
            continue
        for i, seg in enumerate(annotations.load(f"{data.LABELS}/{file.name}")["segments"]):
            entry = {**seg, "shoot": file.stem, "index": i, "piece": piece(seg)}
            found.setdefault(seg.get("project"), []).append(entry)
    return found


def segments(project):
    """The project's segments from every shoot."""
    return by_project().get(project, [])


def piece(seg):
    return f"{Path(seg['src']).stem}-{seg['start']:g}-{seg['end']:g}.mp4"


def cut(seg, dst):
    """Cut one piece whole or not at all, saying in plain words why when ffmpeg can't."""
    src = data.path(seg["src"])
    if not src.is_file():
        sys.exit(f"the raw clip {seg['src']} isn't in the store: is Drive still syncing it, or was it moved?")
    part = dst.with_name(f".{dst.name}.part.mp4")
    run = ["ffmpeg", "-v", "error", "-y", "-ss", f"{seg['start']}", "-to", f"{seg['end']}"]
    run += ["-i", str(src), "-vf", f"scale=-2:{HEIGHT}", "-c:v", "libx264", "-preset", "veryfast"]
    run += ["-crf", "24", "-c:a", "aac", str(part)]
    done = subprocess.run(run, capture_output=True, text=True)
    if done.returncode:
        part.unlink(missing_ok=True)
        why = (done.stderr.strip().splitlines() or ["no reason given"])[-1]
        sys.exit(f"ffmpeg couldn't cut {Path(seg['src']).name} {seg['start']:g}–{seg['end']:g} s: {why}")
    part.rename(dst)


def slice(project):
    """Cut the project's kept segments into silver and write segments.json; drop stale pieces."""
    kept = [s for s in segments(project) if s.get("verdict") == "keep"]
    dest = data.path(f"silver/{project}")
    if not kept and not dest.is_dir():  # with silver already cut, no kept segment means empty it
        sys.exit(f"{project} has no kept segments yet: annotate and review its clips first")
    dest.mkdir(parents=True, exist_ok=True)
    for left in dest.glob(".*.part.mp4"):  # a cut that was stopped halfway
        left.unlink()
    made = 0
    for seg in kept:
        if not (dest / seg["piece"]).exists():
            cut(seg, dest / seg["piece"])
            made += 1
    names = {s["piece"] for s in kept}
    for old in dest.glob("*.mp4"):
        if old.name not in names:
            old.unlink()
    annotations.write(dest / "segments.json", annotations.rows(kept) + "\n")
    print(f"silver: {project} ({len(kept)} pieces, {made} cut now)")


def seen(seg):
    """A segment as the user saw it on the page: the app sends it back with a change, so a save never
    lands on another segment after Claude or another account changed the file (indexes shift)."""
    return f"{seg['src']}@{seg['start']:g}-{seg['end']:g}"


def find(found, index, shoot, saw):
    """The index of the segment the user saw: where it was, or where it moved to in the meantime."""
    segs = found["segments"]
    if not saw or index < len(segs) and seen(segs[index]) == saw:
        if index >= len(segs):
            sys.exit(f"shoot {shoot} has no segment {index}: reload to see its segments now")
        return index
    moved = [i for i, s in enumerate(segs) if seen(s) == saw]
    if len(moved) == 1:
        return moved[0]
    clip, times = saw.rsplit("@", 1)
    sys.exit(
        f"{Path(clip).name} {times.replace('-', '–')} s was changed elsewhere since you opened it "
        "(by Claude, the review page or another account): nothing was saved. Look at it again, then save."
    )


def length(src):
    """The raw clip's length in seconds, or None when ffprobe can't tell (then no limit is checked)."""
    try:
        return timeline.duration(data.path(src))
    except ValueError:
        return None


def segment(shoot, index, start, end, verdict="keep", saw=""):
    """Change one segment's seconds and verdict, as a user does in the app, then cut silver again.
    The order keeps the store whole: check, cut the new piece, then save the annotation, so a failure
    leaves both as they were. Saving what is already saved changes nothing."""
    if verdict not in ("keep", "reject"):
        sys.exit(f"a segment is kept or rejected, not {verdict!r}")
    path = f"{data.LABELS}/{shoot}.json"
    found = annotations.load(path)
    index = find(found, int(index), shoot, saw)
    seg = found["segments"][index]
    start, end = round(float(start), 2), round(float(end), 2)
    if not 0 <= start < end:
        sys.exit(f"the end ({end:g} s) must come after the start ({start:g} s), which can't be below 0")
    if (whole := length(seg["src"])) is not None and end > whole + annotations.SLACK:
        sys.exit(f"{Path(seg['src']).name} is {whole:.1f} s long, so a segment can't end at {end:g} s")
    new = {**seg, "start": start, "end": end, "verdict": verdict}
    project, name = seg.get("project"), piece(new)
    if verdict == "keep" and project:
        dest = data.path(f"silver/{project}/{name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            cut(new, dest)
    if new != seg:
        found["segments"][index] = new
        try:
            annotations.save(path, found, annotations.lessons())
        except ValueError as error:
            sys.exit(str(error))
    if project:
        slice(project)
    print(said(new, changed=new != seg))


def tag(shoot, index, label, tags, saw=""):
    """Set what a segment shows, as a user does in the app: its label and its tags (comma-separated).
    A tag used for the first time joins the shared list (annotations.TAGS)."""
    if label not in annotations.LABELS:
        sys.exit(f"a label is one of {', '.join(x or 'none' for x in annotations.LABELS)}, not {label!r}")
    names = list(dict.fromkeys(n for n in map(annotations.tag_name, tags.split(",")) if n))
    path = f"{data.LABELS}/{shoot}.json"
    found = annotations.load(path)
    index = find(found, int(index), shoot, saw)
    seg = found["segments"][index]
    new = {k: v for k, v in seg.items() if k not in ("label", "tags")}
    new |= {"label": label, **({"tags": names} if names else {})}
    what = f"{Path(seg['src']).name} {seg['start']:g}–{seg['end']:g} s"
    shown = " · ".join([label or "not labelled", *names])
    if new == seg:
        return print(f"already saved, nothing changed: {what} is {shown}")
    found["segments"][index] = new
    try:
        learned = annotations.save(path, found, annotations.lessons())
    except ValueError as error:
        sys.exit(str(error))
    if seg.get("project") and seg.get("verdict") == "keep":
        slice(seg["project"])  # its segments.json carries the label and tags
    added = f" (new in the tag list: {', '.join(learned)})" if learned else ""
    print(f"saved: {what} is {shown}{added}")


def said(seg, changed=True):
    """The one line the app shows after a save: what is in effect now for the edits Claude makes."""
    what = f"{Path(seg['src']).name} {seg['start']:g}–{seg['end']:g} s"
    done = "saved" if changed else "already saved, nothing changed"
    if not seg.get("project"):
        return f"{done}: {what} {seg['verdict']}, tagged with no project, so it is in no project's silver"
    if seg["verdict"] == "keep":
        return f"{done}: {what} kept, in silver as {piece(seg)}: edits may use it"
    return f"{done}: {what} rejected, not in silver: edits won't use it"


def listing(project):
    """What silver holds for the app: the segments.json of the project, or [] before its first cut."""
    file = data.path(f"silver/{project}/segments.json")
    return json.loads(file.read_text()) if file.is_file() else []
