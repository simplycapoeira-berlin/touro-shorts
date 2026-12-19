"""The store: the one place the app keeps data, in medallion layers, in a shared Drive folder.

    <store>/store.json                 marks the folder as a store (its version and layers)
    <store>/bronze/inbox/              new footage, from a phone or dropped on the page
    <store>/bronze/<project>/          the raw clips as delivered
    <store>/silver/<project>/          the cut segments; silver/annotations/ holds each shoot's labels
    <store>/gold/<project>/            every render (a video) and cover (a thumbnail); edits/ made them
    <store>/archive/<name>/<layer>/    archived copies, verified like every copy (archive.py)
    <store>/jobs.jsonl                 the history

This computer finds its store through $TOURO_STORE, else the first line of `store.local` in the
repository (git-ignored, since the path names the user). `migrate` moves an older `data/` folder in.
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

from . import archive, data

LAYERS = ("bronze", "silver", "gold")
VERSION = 1
LOCAL = Path(__file__).parents[2] / "store.local"
SHARED = ("inbox", "annotations")  # layer folders that belong to no project


def root():
    """The store this computer works in, or None when it has none (or Drive isn't running)."""
    setting = os.environ.get("TOURO_STORE") or (LOCAL.read_text().strip() if LOCAL.is_file() else "")
    folder = Path(os.path.expanduser(setting))
    return folder if setting and (folder / "store.json").is_file() else None


def here():
    """The store, or a stop that says how to get one."""
    folder = root()
    if folder is None:
        sys.exit("no store on this computer: run `touro-shorts store <folder>` with the shared Drive folder")
    return folder


def init(folder):
    """Make a folder a store (its layers and store.json) and remember it as this computer's store."""
    folder = Path(os.path.expanduser(folder))
    if not folder.is_dir():
        sys.exit(f"{folder} is not a folder: create it, or pick the shared Drive folder")
    for layer in (*LAYERS, "archive"):
        (folder / layer).mkdir(exist_ok=True)
    mark = folder / "store.json"
    if not mark.is_file():
        mark.write_text(json.dumps({"version": VERSION, "layers": list(LAYERS)}, indent=2) + "\n")
    LOCAL.write_text(f"{folder}\n")
    print(f"store: {folder}")


def layer(name, project=""):
    """A layer's folder in the store, or one project's folder in it."""
    if name not in LAYERS:
        sys.exit(f"layer is bronze, silver or gold, not {name!r}")
    return here() / name / project if project else here() / name


def projects():
    """Every project in the store, in any layer, newest shoot first."""
    names = {f.name for name in LAYERS for f in layer(name).glob("*") if f.is_dir() and not f.name.startswith(".")}
    return sorted(names - set(SHARED), reverse=True)


def relocate(text):
    """Paths in an edit or annotation file, from the data folder's layout to the store's."""
    text = re.sub(r"projects/([\w.-]+)/in/", r"bronze/\1/", text)
    text = re.sub(r"projects/([\w.-]+)/out/", r"gold/\1/", text)
    return re.sub(r'(?<=")in/', "bronze/inbox/", text)


def _copy(files, dest, rewrite=False):
    """Copy files into a store folder, verified; edit and annotation files get the store's paths."""
    files = [f for f in files if f.is_file() and not f.name.startswith(".")]
    if files and not rewrite:
        archive.archive(files, dest)
    elif files:
        with tempfile.TemporaryDirectory() as tmp:
            moved = [Path(tmp) / f.name for f in files]
            for f, new in zip(files, moved, strict=True):
                new.write_text(relocate(f.read_text()))
            archive.archive(moved, dest)
    return len(files)


def migrate():
    """Copy an older data folder into the store: raw clips to bronze, renders and edits to gold,
    annotations to silver, the inbox to bronze/inbox. Copies are verified; nothing is deleted."""
    store, source = here(), data.root()
    count = _copy(sorted(data.path("in").glob("*")), store / "bronze/inbox")
    count += _copy(sorted(data.path("annotations").glob("*.json")), store / "silver/annotations", rewrite=True)
    for folder in sorted(data.path("projects").glob("*")):
        if folder.is_dir():
            count += _copy(sorted((folder / "in").glob("*")), store / "bronze" / folder.name)
            count += _copy(sorted((folder / "out").glob("*")), store / "gold" / folder.name)
            count += _copy(sorted(folder.glob("*.json")), store / "gold" / folder.name / "edits", rewrite=True)
    print(f"store: {count} files from {source} are in {store}, verified; {source} can go once you've checked")
