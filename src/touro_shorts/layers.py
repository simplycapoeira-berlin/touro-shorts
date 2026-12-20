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

from . import data, timeline

VIDEO = {".mov", ".mp4", ".m4v"}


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
    print(f"gold: {project} + {name} ({kind(name)})")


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
