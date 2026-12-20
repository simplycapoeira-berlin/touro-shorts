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

from . import annotations, data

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
    part = dst.with_name(f".{dst.name}.part.mp4")
    run = ["ffmpeg", "-v", "error", "-y", "-ss", f"{seg['start']}", "-to", f"{seg['end']}"]
    run += ["-i", str(data.path(seg["src"])), "-vf", f"scale=-2:{HEIGHT}", "-c:v", "libx264", "-preset", "veryfast"]
    run += ["-crf", "24", "-c:a", "aac", str(part)]
    subprocess.run(run, check=True)
    part.rename(dst)


def slice(project):
    """Cut the project's kept segments into silver and write segments.json; drop stale pieces."""
    kept = [s for s in segments(project) if s.get("verdict") == "keep"]
    dest = data.path(f"silver/{project}")
    if not kept and not dest.is_dir():  # with silver already cut, no kept segment means empty it
        sys.exit(f"{project} has no kept segments yet: annotate and review its clips first")
    dest.mkdir(parents=True, exist_ok=True)
    made = 0
    for seg in kept:
        if not (dest / seg["piece"]).exists():
            cut(seg, dest / seg["piece"])
            made += 1
    names = {s["piece"] for s in kept}
    for old in dest.glob("*.mp4"):
        if old.name not in names:
            old.unlink()
    (dest / "segments.json").write_text(annotations.rows(kept) + "\n")
    print(f"silver: {project} ({len(kept)} pieces, {made} cut now)")


def segment(shoot, index, start, end, verdict="keep"):
    """Change one segment's seconds and verdict, as a user does in the app, then cut silver again."""
    path = f"{data.LABELS}/{shoot}.json"
    found = annotations.load(path)
    seg = found["segments"][int(index)]
    seg.update(start=round(float(start), 2), end=round(float(end), 2), verdict=verdict)
    if not 0 <= seg["start"] < seg["end"]:
        sys.exit(f"the end ({seg['end']:g} s) must come after the start ({seg['start']:g} s), which can't be below 0")
    try:
        annotations.save(path, found, annotations.lessons())
    except ValueError as error:
        sys.exit(str(error))
    print(f"{shoot} #{index}: {seg['start']}-{seg['end']} {verdict}")
    if seg.get("project"):
        slice(seg["project"])


def listing(project):
    """What silver holds for the app: the segments.json of the project, or [] before its first cut."""
    file = data.path(f"silver/{project}/segments.json")
    return json.loads(file.read_text()) if file.is_file() else []
