"""Layers: every project lives in three folders of the store, like a medallion (data.py has the layout).

    bronze/<project>/   the raw footage as delivered, with delivery.json (each clip's size and length)
    silver/<project>/   the clipped, annotated pieces of that footage and their segments.json (clips.py)
    gold/<project>/     the results: every version of every edit (a video) and its covers (thumbnails)

Clips reach bronze when they are sorted into a project (projects.py); renders and covers are made
in gold. A version leaves gold only when a user removes it (`drop`); silver is cut again from bronze
whenever its segments change.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

from . import data, thumbnail, timeline

VIDEO = {".mov", ".mp4", ".m4v"}
POSTER_W = 360  # px: a Share card's poster, small enough to upload with every shared version


def kind(name):
    """What a file in gold is: a video, or a thumbnail (a cover to post with one)."""
    return "video" if Path(name).suffix.lower() in VIDEO else "thumbnail"


def gold(project):
    """The project's versions and covers in gold, by name; its edit files and manifests aren't results."""
    found = data.path(data.results(project))
    return sorted(f.name for f in found.glob("*") if f.is_file() and f.suffix != ".json" and ".part" not in f.name)


def deliver(project):
    """Write bronze/<project>/delivery.json: each raw clip's size and length, as delivered."""
    folder = data.path(data.raw(project))
    clips = sorted(f for f in folder.glob("*") if f.suffix.lower() in VIDEO and not f.name.startswith("."))
    found = {f.name: {"bytes": f.stat().st_size, "seconds": round(timeline.duration(f), 2)} for f in clips}
    (folder / "delivery.json").write_text(json.dumps({"project": project, "clips": found}, indent=2) + "\n")


def share(project, name):
    """Check that a render or cover is in gold before the app puts it on the Share wall (and log it),
    and name its own Drive link when Drive has one, for the wall's Download."""
    if "/" in name or name not in gold(project):
        sys.exit(f"no render or cover {name} in gold/{project}")
    if found := drive_id(data.path(data.results(project)) / name):
        print(f"link: https://drive.google.com/file/d/{found}/view")
    if kind(name) == "video" and (found := poster(project, name)):
        print(f"poster: {found}")
    print(f"gold: {project} + {name} ({kind(name)})")


def poster(project, name):
    """Write gold/<project>/posters/<render>.jpg: one frame of the video itself that shows its move
    (thumbnail.moment), so every video on the Share wall has a picture, cover or not. Returns its path,
    or None for a file ffmpeg can't read: the video is still shared, its card shows its name instead."""
    render = data.path(data.results(project)) / name
    try:
        length = timeline.duration(render)
    except ValueError:
        return None
    at = shows(project, name, length)
    rel = f"{data.results(project)}/posters/{render.stem}.jpg"
    data.path(rel).parent.mkdir(exist_ok=True)
    return rel if still(render, min(at, length - 0.1), data.path(rel), f"scale={POSTER_W}:-2") else None


def shows(project, name, length):
    """The second of a render that shows its move: its edit knows (thumbnail.moment), else about the hook's peak."""
    edit = made_by(project, re.sub(r"-v\d+$", "", Path(name).stem))  # the stem before versions.py numbered it
    return thumbnail.moment(edit, length) if edit else min(thumbnail.PEAK, length / 2)


def still(video, at, dst, size):
    """Write one frame of a video as a JPEG, sized by an ffmpeg filter; whether it worked."""
    frame = ["-frames:v", "1", "-vf", size, "-q:v", "3", str(dst)]
    done = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(at, 0):.3f}", "-i", str(video), *frame])
    return done.returncode == 0 and dst.is_file()


def made_by(project, stem):
    """The edit whose output the render is a version of, or None (a render made without an edit file)."""
    for path in data.records(f"{data.edits(project)}/*.json"):
        edit = json.loads(path.read_text())
        if Path(edit.get("output", "")).stem == stem:
            return edit
    return None


def drive_id(path):
    """The file's id in Google Drive, as Drive for desktop on a Mac marks it, so Share's Download opens
    that one file. None until Drive has uploaded it, or where no Drive syncs the store."""
    try:
        run = subprocess.run(["xattr", "-p", "com.google.drivefs.item-id#S", str(path)], capture_output=True, text=True)
    except OSError:
        return None
    found = run.stdout.strip()
    return found if run.returncode == 0 and re.fullmatch(r"[A-Za-z0-9_-]{20,}", found) else None


def drop(project, name):
    """Remove one version (or cover) from gold, when a user asks for it."""
    folder = data.path(data.results(project))
    if "/" in name or not (folder / name).is_file():
        sys.exit(f"no version {name} in gold/{project}")
    (folder / name).unlink()
    manifest = folder / "manifest.json"
    if manifest.is_file():
        kept = {k: v for k, v in json.loads(manifest.read_text()).items() if k != name}
        manifest.write_text(json.dumps(kept, indent=2, sort_keys=True) + "\n")
    print(f"removed {name} from {project}")
