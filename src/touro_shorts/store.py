"""The store: the one place the app keeps data, in medallion layers, in a shared Drive folder.

    <store>/store.json                 marks the folder as a store (its version and layers)
    <store>/bronze/inbox/              new footage, from a phone or dropped on the page
    <store>/bronze/<project>/          the raw clips as delivered
    <store>/silver/<project>/          the cut segments; silver/annotations/ holds each shoot's labels
    <store>/gold/<project>/            every render (a video) and cover (a thumbnail); edits/ made them
    <store>/archive/<name>/<layer>/    archived copies, verified like every copy (archive.py)
    <store>/jobs/<who>@<computer>.jsonl  the history, one log per account (jobs.py)

This computer finds its store through $TOURO_STORE, else the first line of `store.local` in the
repository (git-ignored, since the path names the user). `migrate` moves an older `data/` folder in.
"""

import contextlib
import hashlib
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
OLD = Path(__file__).parents[2] / "data"  # where data lived before the store (migrate)
PLACES = ("~/Library/CloudStorage", "~/Google Drive", "~/My Drive")  # where Drive for desktop shows Drive
SHARED = ("inbox", "annotations", "previews", "sheets")  # layer folders that belong to no project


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


def find(base, depth=12):
    """Folders under base that are a store, or hold the layers (bronze/ and gold/), nearest first."""
    found, level = [], [Path(os.path.expanduser(base))]
    for _ in range(depth):
        below = []
        for folder in level:
            try:
                subs = [f for f in folder.iterdir() if f.is_dir() and not f.name.startswith(".")]
            except OSError:  # unreadable, or a Drive folder that isn't on this computer
                continue
            if (folder / "store.json").is_file() or {"bronze", "gold"} <= {f.name for f in subs}:
                found.append(folder)
            else:
                below += subs
        level = below
    return found


def init(folder=""):
    """Make a folder this computer's store (its layers and store.json) and remember it in store.local.
    Without a folder, look for it where Drive for desktop keeps Drive; with one, use the store in or
    under it, or start one there."""
    places = [folder] if folder else [p for p in PLACES if Path(os.path.expanduser(p)).is_dir()]
    found = [f for place in places for f in find(place)]
    if folder and not found and Path(os.path.expanduser(folder)).is_dir():
        found = [Path(os.path.expanduser(folder))]
    if len(found) != 1:
        where = "\n".join(map(str, found)) or "no store, or folder with bronze/ and gold/, in it"
        sys.exit(f"{where}\npick the shared folder that holds bronze, silver and gold")
    for layer in (*LAYERS, "archive"):
        (found[0] / layer).mkdir(exist_ok=True)
    mark = found[0] / "store.json"
    if not mark.is_file():
        mark.write_text(json.dumps({"version": VERSION, "layers": list(LAYERS)}, indent=2) + "\n")
    LOCAL.write_text(f"{found[0]}\n")
    print(f"store: {found[0]}")


def projects():
    """Every project in the store, in any layer, newest shoot first."""
    names = {f.name for name in LAYERS for f in data.path(name).glob("*") if f.is_dir() and not f.name.startswith(".")}
    return sorted(names - set(SHARED), reverse=True)


def stamp():
    """What the store holds now, in one short string that changes whenever a file in a layer, or the
    history, is added, removed, renamed or rewritten: by this computer, a render by Claude, or Drive syncing
    in another account's work. Work in progress (.part, hidden) and the previews the page makes are left
    out. Renders and clips are never rewritten in place (versions), so only their names are read; the JSON
    files that are (segments, annotations, edits, job logs) are looked at too. On a Drive folder every look
    costs, so this is one listing per folder and one look per JSON file."""
    top, seen = data.root(), hashlib.sha1()
    folders = [top / layer for layer in LAYERS] + [top / "jobs"]
    while folders:
        folder = folders.pop()
        with contextlib.suppress(OSError):  # not there (yet), or gone while listing: the next stamp says so
            for entry in sorted(os.scandir(folder), key=lambda e: e.name):
                if entry.name.startswith(".") or ".part" in entry.name or entry.name in ("previews", "sheets"):
                    continue
                seen.update(f"{entry.path}\n".encode())
                if entry.is_dir():
                    folders.append(Path(entry.path))
                elif entry.name.endswith((".json", ".jsonl")):
                    info = entry.stat()
                    seen.update(f"{info.st_size} {info.st_mtime_ns}\n".encode())
    with contextlib.suppress(OSError):  # an older store's one shared log
        seen.update(str((top / "jobs.jsonl").stat().st_mtime_ns).encode())
    return seen.hexdigest()[:12]


def relocate(text):
    """Paths in an edit or annotation file, from the data folder's layout to the store's."""
    text = re.sub(r'(?<=")annotations/', "silver/annotations/", text)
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


def migrate(source=""):
    """Copy an older data folder into the store: raw clips to bronze, renders and edits to gold,
    annotations to silver, the inbox to bronze/inbox. Copies are verified; nothing is deleted."""
    store, old = here(), Path(os.path.expanduser(source)) if source else OLD
    if not old.is_dir():
        sys.exit(f"no data folder at {old}: nothing to move")
    count = _copy(sorted((old / "in").glob("*")), store / data.INBOX)
    count += _copy(sorted((old / "annotations").glob("*.json")), store / data.LABELS, rewrite=True)
    for folder in sorted((old / "projects").glob("*")):
        if folder.is_dir():
            count += _copy(sorted((folder / "in").glob("*")), store / data.raw(folder.name))
            count += _copy(sorted((folder / "out").glob("*")), store / data.results(folder.name))
            count += _copy(sorted(folder.glob("*.json")), store / data.edits(folder.name), rewrite=True)
    print(f"store: {count} files from {old} are in {store}, verified; {old} can go once you've checked")
