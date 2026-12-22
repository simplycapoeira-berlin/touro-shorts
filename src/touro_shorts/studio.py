"""The studio: one local page for the whole job. Drop clips in, pick segments, compare and share versions.

It shows what is on disk and runs a few steps itself; editing is asked of Claude in the user's own
project, not here. It listens on 127.0.0.1 only and refuses requests from other sites, because a step
changes files."""

import contextlib
import io
import json
import mimetypes
import threading
import time
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from . import annotations, archive, clips, data, jobs, layers, pictures, review, store, thumbnail

VIDEO = {".mov", ".mp4", ".m4v"}
SHOWN = VIDEO | {".jpg", ".jpeg", ".png"}


def shown(rel):
    """Whether a data path is one the page may show: a clip in the inbox, or a project's raw clip
    (bronze), cut piece (silver), render or cover (gold), or its picture. Nothing else on disk is ever served."""
    parts = Path(rel).parts
    if Path(rel).parent.as_posix() == pictures.FOLDER:
        return Path(rel).suffix == ".jpg"
    layer = len(parts) == 3 and parts[0] in store.LAYERS and parts[1] not in store.SHARED[1:]
    return layer and ".." not in parts and Path(rel).suffix.lower() in SHOWN


def dated(folder):
    """(When it last changed, data path) of each file shown, newest first, so the latest version is on
    top; work in progress (.part, .timeline) is hidden."""
    found = [f for f in folder.glob("*") if f.suffix.lower() in SHOWN and ".part" not in f.name]
    found = [f for f in found if ".timeline" not in f.name and not f.name.startswith(".")]
    return sorted(((f.stat().st_mtime, data.rel(f)) for f in found), key=lambda f: f[0], reverse=True)


def files(folder):
    return [rel for _, rel in dated(folder)]


def project(name, segs, drawn=frozenset()):
    """A project as the app shows it, with its stage: filmed (raw footage), clipped (segments kept) or
    edited (renders in gold). Ready, scheduled and published are what Share says about a version.
    It last changed when its newest raw clip, render or cover did (seconds, None without any).
    Its picture (pictures.py) is "" until it is made; `drawn` holds the names of those that are."""
    raw, results = dated(data.path(data.raw(name))), dated(data.path(data.results(name)))
    out = [rel for _, rel in results]
    renders = [f for f in out if layers.kind(f) == "video"]
    kept = any(s.get("verdict") == "keep" for s in segs)
    stage = "edited" if renders else "clipped" if kept else "filmed"
    on_disk = {f.name for f in data.path(f"silver/{name}").glob("*.mp4")}  # listed and really there (synced)
    cut = {s["piece"] for s in clips.listing(name)} & on_disk
    segs = [s | {"seen": clips.seen(s), "cut": s.get("verdict") == "keep" and s["piece"] in cut} for s in segs]
    found = {"name": name, "stage": stage, "edits": [e.name for e in data.records(f"{data.edits(name)}/*.json")]}
    found |= {
        "clips": [rel for _, rel in raw],
        "changed": max((when for when, _ in raw + results), default=None),
        "out": out,
        "gold": [Path(f).name for f in out],
        "picture": f"{pictures.FOLDER}/{picture}" if (picture := pictures.name(name, stage)) in drawn else "",
        "segments": segs,
    }
    return found | {"silver": sorted(cut)}


def state():
    if not data.ready():  # no store yet: the page asks for one
        return {
            "accepts": sorted(VIDEO),
            "data": "",
            "drive": "",
            "inbox": [],
            "shoots": [],
            "projects": [],
            "jobs": [],
        }
    segs, drawn = clips.by_project(), pictures.listed()
    return {
        "accepts": sorted(VIDEO),
        "data": str(data.root().resolve()),  # the store: where the desktop app reads clips and writes uploads
        "drive": str(data.root().resolve()),  # the page's name for the store (its Store card)
        "inbox": files(data.path(data.INBOX)),
        "shoots": [p.stem for p in data.records(f"{data.LABELS}/*.json") if p.stem != "lessons"],
        "projects": [project(p, segs.get(p, []), drawn) for p in store.projects()],
        "archives": sorted(f.name for f in data.path("archive").glob("*") if f.is_dir()),
        "tags": annotations.tag_list(),
        "jobs": jobs.recent(),
    }


def illustrate():
    """Make the missing picture of every project without a cover; print, as JSON, those made and why others
    couldn't be, so the page shows them without reading the store again."""
    made, failed = {}, {}
    for p in state()["projects"]:
        if p["picture"] or any(layers.kind(f) == "thumbnail" for f in p["out"]):
            continue
        try:
            made[p["name"]] = pictures.make(p)
        except ValueError as why:
            failed[p["name"]] = str(why)
    print(json.dumps({"made": made, "failed": failed}))


WATCH = 2.0  # seconds between looks at the store: a new render shows within this, plus a redraw
BUSY = 10.0  # while the store keeps changing (Drive syncing a shoot in), an update at most this often


def watch():
    """The store's stamp and what the app shows (state), as one JSON line now and on every change, until
    stopped: the desktop app reads it to show new results by itself, whoever made them (store.stamp),
    without starting a process per look. A change is sent once the store holds still for a look, so a
    shoot that Drive syncs in file by file is one update, and at least every BUSY seconds until it does."""
    sent = last = None
    since = 0.0
    while True:
        now = store.stamp() if data.ready() else ""
        if now != sent and (now == last or sent is None or time.time() - since >= BUSY):
            print(json.dumps({"stamp": now, "state": state()}), flush=True)
            sent, since = now, time.time()
        last = now
        time.sleep(WATCH)


STEPS = {  # what the page's buttons may run: name -> (function, how many arguments)
    "share": (layers.share, 2),
    "drop": (layers.drop, 2),
    "slice": (clips.slice, 1),
    "segment": (clips.segment, 5),
    "tag": (clips.tag, 5),
    "pictures": (illustrate, 0),
    "covers": (thumbnail.covers, 1),
    "thumbnail": (thumbnail.make, 3),
    "store": (store.init, None),  # no folder: look for it; one folder: the one the user picked
    "archive": (archive.archive_layers, None),
}


def allowed(name, args):
    """The step a page's request names, if its arguments are a real project, file or shoot."""
    step, count = STEPS.get(name, (None, -1))
    if name == "archive":  # archive_layers checks its name, layer and picks itself, before it copies anything
        return step if isinstance(args, list) and 2 <= len(args) <= 40 else None
    if name == "segment" and isinstance(args, list) and len(args) == 6:  # with the segment as the page saw it
        args = args[:5]
    if not isinstance(args, list) or len(args) != count and not (count is None and len(args) <= 1):
        return None
    if name in ("store", "pictures"):
        return step  # nothing to check; or a folder on this computer; init only reads it, or starts the layers in it
    if name in ("share", "drop"):
        ok = shown(f"{data.results(args[0])}/{args[1]}")
    elif name == "segment":
        ok = args[0] in state()["shoots"] and args[4] in ("keep", "reject")
    elif name == "thumbnail":  # an edit in the store, and the raw clip its frame comes from
        edits = [data.rel(f) for f in data.records(f"{data.edits('*')}/*.json")]
        ok = args[0] in edits and args[2].startswith("bronze/") and shown(args[2])
    elif name == "tag":
        ok = args[0] in state()["shoots"]
    else:
        ok = args[0] in store.projects()
    return step if ok else None


class Studio(review.Review):
    def do_GET(self):
        if self.path == "/":
            self.page("studio.html")
        elif self.path == "/state":
            self.reply(200, json.dumps(state()).encode(), "application/json")
        elif self.path == "/stamp":  # the page asks every few seconds; the answer changes with the store
            self.reply(200, json.dumps({"stamp": store.stamp() if data.ready() else ""}).encode(), "application/json")
        elif self.path.startswith("/file/") and shown(rel := unquote(self.path.removeprefix("/file/"))):
            kind = mimetypes.guess_type(rel)[0] or "video/mp4"
            if kind.startswith("video") or Path(rel).suffix.lower() == ".mov":
                self.send_file(data.path(rel))  # ranges, so players can seek
            else:
                self.reply(200, data.path(rel).read_bytes(), kind)
        elif not self.page(self.path[1:]):
            self.reply(404, b"not found", "text/plain")

    def do_POST(self):
        if not self.from_here():
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/step" and (step := allowed(body.get("name"), body.get("args"))):
            self.run(body["name"], step, *map(str, body["args"]))
        elif self.path == "/review" and body.get("shoot") in state()["shoots"]:
            # shortcut: every click starts another review server on a free port; fine for one user
            threading.Thread(target=review.serve, args=(f"{data.LABELS}/{body['shoot']}.json",), daemon=True).start()
            self.reply(200, b"opening", "text/plain")
        else:
            self.reply(404, b"not found", "text/plain")

    def do_PUT(self):
        """Upload one clip into the inbox. Never overwrites: a second IMG_7183.MOV is refused."""
        if not self.from_here():
            return
        name = Path(unquote(self.path.removeprefix("/upload/"))).name
        dst = data.path(data.INBOX) / name
        if not self.path.startswith("/upload/") or name.startswith(".") or dst.suffix.lower() not in VIDEO:
            return self.reply(400, b"only .mov/.mp4/.m4v clips", "text/plain")
        if dst.exists():
            return self.reply(409, f"{data.INBOX}/{name} is already in the inbox".encode(), "text/plain")
        dst.parent.mkdir(parents=True, exist_ok=True)
        part, left = dst.with_name(f".{name}.part"), int(self.headers["Content-Length"])
        with part.open("wb") as f:
            while left:
                chunk = self.rfile.read(min(left, 1 << 20))
                if not chunk:
                    part.unlink()  # the upload broke off: no half clip in the inbox
                    return self.reply(400, b"upload interrupted", "text/plain")
                f.write(chunk)
                left -= len(chunk)
        part.replace(dst)
        self.reply(200, str(dst).encode(), "text/plain")

    def run(self, name, step, *args):
        """A step the page starts itself, recorded as a job: what it printed, or why it stopped."""
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                jobs.run(name, step, *args)
        except (SystemExit, Exception) as stop:
            return self.reply(409, str(stop).encode(), "text/plain")
        self.reply(200, out.getvalue().encode(), "text/plain")


def handler():
    return Studio


def serve(port=8770):
    try:
        server = ThreadingHTTPServer(("127.0.0.1", int(port)), handler())
    except OSError:  # the port is taken: any free one will do, the browser is opened at it
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler())
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"studio at {url}  (Ctrl-C to stop)", flush=True)
    webbrowser.open(url)
    server.serve_forever()
