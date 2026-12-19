"""Archives: copy a store's layers, picked by project or shoot date, into archive/<name>/ (archive A,
say), and prove every copy is intact; a layer gives its files up only once their copies check out.

Copies are verified by sha256 and recorded in the folder's manifest.json. Archiving is
idempotent: identical files already there are skipped, and a *different* file with the same name
stops the run instead of being overwritten. Nothing is ever deleted from the source.
"""

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from . import data, store


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def archive(files, dest):
    """Copy files into dest (created if missing); returns the manifest {name: sha256}."""
    dest.mkdir(parents=True, exist_ok=True)
    manifest_path = dest / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for src in dict.fromkeys(Path(f).resolve() for f in files):  # same clip used twice = one copy
        target, digest = dest / src.name, sha256(src)
        if target.exists():
            if sha256(target) != digest:
                sys.exit(f"not overwriting {target}: a different file with that name is already archived")
        else:
            part = target.with_name(target.name + ".part")  # a crash never leaves a half file under the real name
            shutil.copy2(src, part)
            if sha256(part) != digest:
                part.unlink()
                sys.exit(f"copy of {src.name} is corrupt; nothing was archived under its name")
            part.rename(target)
        manifest[src.name] = digest
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


NAME = re.compile(r"^[\w.-]+$")
DAYS = re.compile(r"^(\d{6})-(\d{6})$")  # a shoot-date range, yymmdd-yymmdd, both days included


def chosen(picks):
    """The store's projects a pick names: project names, shoot-date ranges, or all of them."""
    names = [p for p in picks if not DAYS.match(p)]
    days = [DAYS.match(p).groups() for p in picks if DAYS.match(p)]
    known = store.projects()
    if unknown := [n for n in names if n not in known]:
        sys.exit(f"no project {', '.join(unknown)} in the store")
    found = [p for p in known if (not names or p in names) and all(a <= p[:6] <= b for a, b in days)]
    return found or sys.exit("no project in the store matches: " + " ".join(picks))


def layer_files(layer, project):
    """Every file of a project in one layer, by folder (gold keeps its edits/ apart); hidden files left out."""
    folder = data.path(f"{layer}/{project}")
    found: dict[Path, list[Path]] = {}
    for f in sorted(folder.rglob("*")) if folder.is_dir() else []:
        if f.is_file() and not f.name.startswith(".") and f.name != "manifest.json":
            found.setdefault(f.parent.relative_to(folder), []).append(f)
    return found


def archive_layers(name, layer, *picks):
    """Copy the picked projects' layers into archive/<name>/<layer>/<project>/, verified. `plan` only
    lists what would be copied; `remove` deletes the copies from the layer once every one checks out."""
    if not NAME.match(name):
        sys.exit(f"an archive name is letters, digits, - and _: not {name!r}")
    if layer not in (*store.LAYERS, "all"):
        sys.exit(f"layer is bronze, silver, gold or all, not {layer!r}")
    plan, remove = "plan" in picks, "remove" in picks
    projects = chosen([p for p in picks if p not in ("plan", "remove")])
    layers = store.LAYERS if layer == "all" else (layer,)
    work = [(lay, p, sub, f) for lay in layers for p in projects for sub, f in layer_files(lay, p).items()]
    count, size = sum(len(f) for *_, f in work), sum(x.stat().st_size for *_, f in work for x in f)
    if plan or not count:
        print(f"archive {name}: {count} files, {size / 1e9:.2f} GB from {len(projects)} project(s)")
        return
    for lay, p, sub, files in work:
        dest = data.path(f"archive/{name}/{lay}/{p}") / sub
        manifest = archive(files, dest)
        for f in files if remove else []:
            if sha256(dest / f.name) != manifest[f.name]:
                sys.exit(f"{dest / f.name} doesn't match its source: nothing more removed")
            f.unlink()
    for lay, p, *_ in work if remove else []:
        for folder in sorted(data.path(f"{lay}/{p}").rglob("*"), reverse=True) + [data.path(f"{lay}/{p}")]:
            if folder.is_dir() and not any(f for f in folder.iterdir() if f.name != "manifest.json"):
                shutil.rmtree(folder)  # only a manifest of files that are gone was left
    print(
        f"archive {name}: {count} files, {size / 1e9:.2f} GB, verified" + (", removed from the layer" if remove else "")
    )
