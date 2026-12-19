"""Layers: every project lives in three folders of a shared Google Drive, like a medallion.

    bronze/<project>/   its raw clips, copied from the project's in/
    silver/<project>/   every render and alternative, copied from its out/
    gold/<project>/     the videos chosen to share, promoted from silver

$TOURO_DRIVE points to the shared folder as Google Drive for desktop shows it on this computer
(never committed). The studio fills bronze and silver; only `promote` writes gold, and gold is what
friends open from the Shorts manager. Copies are archive copies: sha256-verified, never
overwritten, never deleted (archive.py).
"""

import os
import sys
from pathlib import Path

from . import archive, data

FOLDERS = {"bronze": "in", "silver": "out"}  # the layers the studio fills, and the project folder each copies


def drive(layer, project):
    root = Path(os.path.expanduser(os.environ.get("TOURO_DRIVE", "")))
    if not os.environ.get("TOURO_DRIVE") or not root.is_dir():
        sys.exit(f"set TOURO_DRIVE to the shared Drive folder on this computer (now: {root or 'unset'})")
    return root / layer / project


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
