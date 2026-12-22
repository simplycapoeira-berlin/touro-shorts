"""Pictures: what a project without a cover shows in the app, one frame of its own footage.

silver/previews/<project>--<stage>.jpg, made once and then only shown: it is no cover, so it is never
in gold or in Share. The stage in its name makes a new one when there is something better to take it
from: the newest render once there is one, else a kept segment, else the first raw clip.
"""

from pathlib import Path

from . import data, layers, timeline

FOLDER = "silver/previews"
SHAPE = "scale=360:640:force_original_aspect_ratio=increase,crop=360:640"  # a tall card, also of a wide clip


def listed():
    """The pictures the store holds, by file name: one look for all projects."""
    return {f.name for f in data.path(FOLDER).glob("*--*.jpg")}


def name(project, stage):
    return f"{project}--{stage}.jpg"


def source(project):
    """(Data path, second or None for its middle) of the frame that shows the project best, or None
    for one with no footage. `project` is as the app shows it (studio.project)."""
    renders = [f for f in project["out"] if layers.kind(f) == "video"]
    if renders:
        return renders[0], None
    moves = [s for s in project["segments"] if s.get("verdict") != "reject"]
    if moves:
        best = max(moves, key=lambda s: (s.get("verdict") == "keep", s.get("label") == "move"))
        return best["src"], (best["start"] + best["end"]) / 2
    return (project["clips"][0], None) if project["clips"] else None


def make(project):
    """Make the project's picture and return its data path; ValueError says why it can't be made."""
    found = source(project)
    if found is None:
        raise ValueError("it has no footage yet")
    src, at = found
    file = data.path(src)
    if not file.is_file():
        raise ValueError(f"{src} isn't on this computer: is Drive still syncing it?")
    try:
        length = timeline.duration(file)
    except ValueError:
        raise ValueError(f"{Path(src).name} can't be read as a video") from None
    if at is None:
        at = layers.shows(project["name"], src, length) if src.startswith("gold/") else length / 2
    dst = data.path(FOLDER) / name(project["name"], project["stage"])
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(f".{dst.stem}.part.jpg")
    if not layers.still(file, min(at, length - 0.1), part, SHAPE):
        part.unlink(missing_ok=True)
        raise ValueError(f"ffmpeg couldn't take a frame of {Path(src).name}")
    part.replace(dst)
    for old in dst.parent.glob(f"{project['name']}--*.jpg"):
        if old != dst:
            old.unlink()  # of an earlier stage
    return data.rel(dst)
