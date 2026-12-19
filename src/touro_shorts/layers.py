"""Layers: every project lives in three folders of a shared Google Drive, like a medallion.

    bronze/inbox/       new clips dropped from a phone, which `collect` brings into the inbox
    bronze/<project>/   the raw footage as delivered, copied from the project's in/, with delivery.json
    silver/<project>/   the clipped, annotated pieces of that footage and their segments.json (clips.py)
    gold/<project>/     the results: every version of every edit (a video) and its covers (thumbnails)

The shared folder is where Google Drive for desktop shows it on this computer: $TOURO_DRIVE, else
the first line of drive.local in the data folder (git-ignored, since the path names the user).
`link` finds it by itself: the folder under Drive for desktop that holds bronze/ and gold/.
Bronze and gold copies are archive copies: sha256-verified, never overwritten (archive.py). A
version leaves gold only when a user removes it (`drop`); silver is cut again from bronze whenever
its segments change.
"""

import json
import os
import shutil
import sys
from pathlib import Path

from . import archive, data, timeline, versions

FOLDERS = {"bronze": "in", "gold": "out"}  # the layers copied from a project folder; silver is cut (clips.py)
VIDEO = {".mov", ".mp4", ".m4v"}
LAYERS = ("bronze", "silver", "gold")
PLACES = ("~/Library/CloudStorage", "~/Google Drive", "~/My Drive")  # where Drive for desktop shows Drive


def root():
    """The shared Drive folder, or None when this computer has none (or Drive isn't running)."""
    local = data.path("drive.local")
    setting = os.environ.get("TOURO_DRIVE") or (local.read_text().strip() if local.is_file() else "")
    folder = Path(os.path.expanduser(setting))
    return folder if setting and folder.is_dir() else None


def find(base, depth=12):
    """Folders under base that hold the layers (bronze/ and gold/), nearest first; hidden folders skipped."""
    found, level = [], [Path(os.path.expanduser(base))]
    for _ in range(depth):
        below = []
        for folder in level:
            try:
                subs = [f for f in folder.iterdir() if f.is_dir() and not f.name.startswith(".")]
            except OSError:  # unreadable, or a Drive folder that isn't on this computer
                continue
            names = {f.name for f in subs}
            if {"bronze", "gold"} <= names:
                found.append(folder)
            else:
                below += subs
        level = below
    return found


def link(folder=""):
    """Remember this computer's shared folder in drive.local. Without a folder, look for it where Drive
    for desktop keeps Drive; with one, use the layers in or under it, or start them there."""
    places = [folder] if folder else [p for p in PLACES if Path(os.path.expanduser(p)).is_dir()]
    found = [f for place in places for f in find(place)]
    if folder and not found and Path(os.path.expanduser(folder)).is_dir():
        found = [Path(os.path.expanduser(folder))]
        for layer in LAYERS:
            (found[0] / layer).mkdir(exist_ok=True)
    if len(found) != 1:
        where = "\n".join(map(str, found)) or "no folder with bronze/ and gold/ in it"
        sys.exit(f"{where}\npick the shared folder that holds bronze, silver and gold")
    data.path("drive.local").write_text(f"{found[0]}\n")
    print(f"drive: {found[0]}")


def drive(layer, project):
    folder = root()
    if folder is None:
        sys.exit("no shared Drive folder: put its path in data/drive.local (or $TOURO_DRIVE); is Drive running?")
    return folder / layer / project


def gold(project):
    """The project's versions and covers in gold; none when there is no Drive here."""
    folder = root()
    found = folder / "gold" / project if folder else None
    return sorted(f.name for f in found.glob("*") if f.is_file() and f.suffix != ".json") if found else []


def push(project, layer):
    """Copy the project's in/ (bronze) or out/ (gold) into its Drive layer; unchanged files are skipped.
    Bronze also gets delivery.json: each clip's size and length, as delivered."""
    if layer not in FOLDERS:
        sys.exit(f"layer is bronze or gold, not {layer!r}: silver is cut from bronze (touro-shorts slice)")
    local = data.path(f"projects/{project}/{FOLDERS[layer]}")
    files = sorted(f for f in local.glob("*") if f.is_file() and not f.name.startswith("."))
    if not files:
        sys.exit(f"nothing to push: {local} has no files")
    dest = drive(layer, project)
    archive.archive(files, dest)
    if layer == "bronze":
        clips = [f for f in files if f.suffix.lower() in VIDEO]
        found = {f.name: {"bytes": f.stat().st_size, "seconds": round(timeline.duration(f), 2)} for f in clips}
        (dest / "delivery.json").write_text(json.dumps({"project": project, "clips": found}, indent=2) + "\n")
    print(f"{layer}: {project} ({len(files)} files)")


def kind(name):
    """What a file in gold is: a video, or a thumbnail (a cover to post with one)."""
    return "video" if Path(name).suffix.lower() in VIDEO else "thumbnail"


def share(project, name):
    """Put one file of out/ in gold now (the app's Share button): a render with its newest cover, or one
    cover alone, so every alternative thumbnail can be downloaded too."""
    stem = data.path(f"projects/{project}/out/{name}")
    if not stem.is_file():
        sys.exit(f"no render or cover {name} in {project}")
    covers = versions.all_versions(stem.with_name(f"{stem.stem.rsplit('-v', 1)[0]}-cover.jpg"))
    picked = [stem, *covers[-1:]] if kind(name) == "video" else [stem]
    archive.archive(picked, drive("gold", project))
    print(f"gold: {project} + {', '.join(f'{f.name} ({kind(f.name)})' for f in picked)}")


def drop(project, name):
    """Remove one version (or cover) from the project, in out/ and in gold, when a user asks for it."""
    local, copy = data.path(f"projects/{project}/out/{name}"), drive("gold", project) / name
    if "/" in name or not (local.is_file() or copy.is_file()):
        sys.exit(f"no version {name} in {project}")
    for f in (local, copy):
        f.unlink(missing_ok=True)
    manifest = copy.parent / "manifest.json"
    if manifest.is_file():
        kept = {k: v for k, v in json.loads(manifest.read_text()).items() if k != name}
        manifest.write_text(json.dumps(kept, indent=2, sort_keys=True) + "\n")
    print(f"removed {name} from {project}")


def phone():
    """Clips waiting in the Drive inbox (bronze/inbox/) that the inbox doesn't have yet."""
    folder, inbox = root(), data.path("in")
    found = folder / "bronze" / "inbox" if folder else None
    if not found or not found.is_dir():
        return []
    clips = [f for f in sorted(found.glob("*")) if f.suffix.lower() in VIDEO]
    return [f for f in clips if not f.name.startswith(".") and not (inbox / f.name).exists()]


def collect():
    """Copy the Drive inbox's new clips into the inbox; the Drive copies stay where they are."""
    drive("bronze", "inbox")  # stops with a reason when this computer has no Drive
    inbox = data.path("in")
    inbox.mkdir(parents=True, exist_ok=True)
    clips = phone()
    for clip in clips:
        part = inbox / f".{clip.name}.part"  # never a half clip under the real name
        shutil.copy2(clip, part)
        part.rename(inbox / clip.name)
    print(f"inbox: + {len(clips)} clip(s) from the Drive inbox")
