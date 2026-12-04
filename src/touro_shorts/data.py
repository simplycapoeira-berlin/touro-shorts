"""Where the data lives: everything users make or bring sits under one folder, so it can be shared or
moved as one piece (decisions/process.md).

    data/projects/<name>/   one movement's edits (committed), raw clips in/ and renders out/
    data/annotations/       each shoot's labelled segments, and the shared lessons.json
    data/in/                the inbox for new footage
    data/out/previews/      small copies of clips for the review page

The folder is `data/` in the repository, or wherever $TOURO_DATA points (a synced Drive folder, a
copy on another computer). Every data path, stored in a file or typed in a command, is relative to
it, so no file changes when the folder moves.
"""

import os
from pathlib import Path


def root():
    """The data folder, read on every call so a test or a session can point it elsewhere."""
    return Path(os.path.expanduser(os.environ.get("TOURO_DATA", "data")))


def path(rel):
    """A data path on disk: env vars and ~ expanded; a relative path is taken from the data folder."""
    p = Path(os.path.expanduser(os.path.expandvars(rel)))
    return p if p.is_absolute() else root() / p


def rel(file):
    """The data path of a file under the data folder, as stored in edits and shown on pages."""
    return Path(file).relative_to(root()).as_posix()
