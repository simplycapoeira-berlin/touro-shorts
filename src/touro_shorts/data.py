"""Where the data lives: everything users make or bring sits in the store (`store.py`), one shared
folder in medallion layers, so every account and computer sees the same data.

    bronze/inbox/             the inbox for new footage, from a phone or dropped on the page
    bronze/<project>/         a project's raw clips
    silver/<project>/         its cut segments (clips.py)
    silver/annotations/       each shoot's labelled segments, and the shared lessons.json
    silver/previews/          small copies of clips for the review page
    gold/<project>/           its renders (videos) and covers (thumbnails), versioned
    gold/<project>/edits/     the edit files that made them

Every data path, stored in a file or typed in a command, is relative to the store, so no file
changes when the store moves. $TOURO_DATA points at a folder in the same layout instead (tests).
"""

import os
from pathlib import Path

INBOX = "bronze/inbox"
LABELS = "silver/annotations"


def root():
    """The store, read on every call so a test or a session can point it elsewhere."""
    from . import store  # store.py copies an older data folder in, so it imports this module

    setting = os.environ.get("TOURO_DATA")
    return Path(os.path.expanduser(setting)) if setting else store.here()


def ready():
    """Whether this computer has a store to work in."""
    from . import store

    return bool(os.environ.get("TOURO_DATA")) or store.root() is not None


def path(rel):
    """A data path on disk: env vars and ~ expanded; a relative path is taken from the store."""
    p = Path(os.path.expanduser(os.path.expandvars(rel)))
    return p if p.is_absolute() else root() / p


def rel(file):
    """The data path of a file in the store, as stored in edits and shown on pages."""
    return Path(file).relative_to(root()).as_posix()


def raw(project):
    return f"bronze/{project}"


def results(project):
    return f"gold/{project}"


def records(pattern):
    """The store's JSON files matching pattern, without the manifest.json that verified copies leave."""
    return sorted(f for f in path(".").glob(pattern) if f.name != "manifest.json")


def edits(project):
    return f"gold/{project}/edits"
