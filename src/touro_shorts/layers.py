"""Layers: every project lives in three folders of a shared Google Drive, like a medallion.

    bronze/inbox/       new clips dropped from a phone, which `collect` brings into the inbox
    bronze/<project>/   its raw clips, copied from the project's in/
    silver/<project>/   every render and alternative, copied from its out/
    gold/<project>/     the videos chosen to share, promoted from silver

The shared folder is where Google Drive for desktop shows it on this computer: $TOURO_DRIVE, else
the first line of drive.local in the data folder (git-ignored, since the path names the user).
The studio fills bronze and silver; only `promote` writes gold, and gold is what friends open from
the Shorts manager. Copies are archive copies: sha256-verified, never
overwritten, never deleted (archive.py).
"""

import os
import shutil
import sys
from pathlib import Path

from . import archive, data, versions

FOLDERS = {"bronze": "in", "silver": "out"}  # the layers the studio fills, and the project folder each copies


def root():
    """The shared Drive folder, or None when this computer has none (or Drive isn't running)."""
    local = data.path("drive.local")
    setting = os.environ.get("TOURO_DRIVE") or (local.read_text().strip() if local.is_file() else "")
    folder = Path(os.path.expanduser(setting))
    return folder if setting and folder.is_dir() else None


def drive(layer, project):
    folder = root()
    if folder is None:
        sys.exit("no shared Drive folder: put its path in data/drive.local (or $TOURO_DRIVE); is Drive running?")
    return folder / layer / project


def gold(project):
    """The project's files friends can already see; none when there is no Drive here."""
    folder = root()
    found = folder / "gold" / project if folder else None
    return sorted(f.name for f in found.glob("*") if f.is_file() and f.suffix != ".json") if found else []


def push(project, layer):
    """Copy the project's in/ (bronze) or out/ (silver) into its Drive layer; unchanged files are skipped."""
    if layer not in FOLDERS:
        sys.exit(f"layer is bronze or silver, not {layer!r}: gold is written only by promote")
    local = data.path(f"projects/{project}/{FOLDERS[layer]}")
    files = sorted(f for f in local.glob("*") if f.is_file() and not f.name.startswith("."))
    if not files:
        sys.exit(f"nothing to push: {local} has no files")
    archive.archive(files, drive(layer, project))
    print(f"{layer}: {project} ({len(files)} files)")


def promote(project, *names):
    """Copy chosen silver files into gold, where friends can see and download them."""
    silver = drive("silver", project)
    missing = [n for n in names if not (silver / n).is_file()]
    if missing:
        sys.exit(f"not in silver yet (push {project} silver first): {', '.join(missing)}")
    archive.archive([silver / n for n in names], drive("gold", project))
    print(f"gold: {project} + {', '.join(names)}")


def share(project, render):
    """Promote in one step: push the project's silver, then put the render and its newest cover in gold."""
    out = data.path(f"projects/{project}/out")
    stem = out / render
    covers = versions.all_versions(stem.with_name(f"{stem.stem.rsplit('-v', 1)[0]}-cover.jpg"))
    push(project, "silver")
    promote(project, render, *[c.name for c in covers[-1:]])


def phone():
    """Clips waiting in the Drive inbox (bronze/inbox/) that the inbox doesn't have yet."""
    folder, inbox = root(), data.path("in")
    found = folder / "bronze" / "inbox" if folder else None
    if not found or not found.is_dir():
        return []
    clips = [f for f in sorted(found.glob("*")) if f.suffix.lower() in {".mov", ".mp4", ".m4v"}]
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
