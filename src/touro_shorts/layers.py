"""Cloud layers: every project lives in three private Cloud Storage buckets, like a medallion.

    bronze  gs://<prefix>-bronze/<project>/   its raw clips, the project's in/
    silver  gs://<prefix>-silver/<project>/   every render and alternative, the project's out/
    gold    gs://<prefix>-gold/<project>/     the videos chosen to share, promoted from silver

The studio works with bronze and silver (`push`, `pull`); only `promote` writes gold, and gold is
all the Shorts manager and its download page can read (cloud/downloads/). The bucket prefix comes
from $TOURO_BUCKETS and the commands use `gcloud storage`, signed in on the editing computer.
Nothing here deletes: a sync only adds and updates, and promoting never replaces a gold file.
"""

import os
import subprocess
import sys

from . import data

FOLDERS = {"bronze": "in", "silver": "out"}  # the layers the studio syncs, and the project folder each mirrors


def bucket(layer):
    prefix = os.environ.get("TOURO_BUCKETS")
    if not prefix:
        sys.exit("set TOURO_BUCKETS to the bucket prefix (terraform output touro_buckets, see infra/README.md)")
    return f"gs://{prefix}-{layer}"


def _ends(project, layer):
    if layer not in FOLDERS:
        sys.exit(f"layer is bronze or silver, not {layer!r}: gold is written only by promote")
    return data.path(f"projects/{project}/{FOLDERS[layer]}"), f"{bucket(layer)}/{project}"


def _gcloud(*args):
    if subprocess.run(["gcloud", "storage", *args]).returncode != 0:
        sys.exit(f"gcloud storage {args[0]} failed (is gcloud signed in?)")


def push(project, layer):
    """Upload the project's in/ (bronze) or out/ (silver); files already there and unchanged are skipped."""
    local, remote = _ends(project, layer)
    if not local.is_dir():
        sys.exit(f"nothing to push: {local} does not exist")
    _gcloud("rsync", "--recursive", str(local), remote)


def pull(project, layer):
    """Download a layer into the project on this computer, e.g. to edit somewhere else."""
    local, remote = _ends(project, layer)
    local.mkdir(parents=True, exist_ok=True)
    _gcloud("rsync", "--recursive", remote, str(local))


def promote(project, *names):
    """Copy chosen silver files to gold, where friends can see and download them."""
    for name in names:
        _gcloud("cp", "--no-clobber", f"{bucket('silver')}/{project}/{name}", f"{bucket('gold')}/{project}/{name}")
        print(f"gold: {project}/{name}")
