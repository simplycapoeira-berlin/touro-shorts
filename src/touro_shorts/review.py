"""The review page: watch every annotated segment, keep or reject it, trim it, leave directions
for Claude and turn rejection reasons into lessons. A local server on 127.0.0.1 plays the raw
clips in place and saves every change straight into the annotation files; nothing is uploaded."""

import hashlib
import json
import re
import subprocess
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from urllib.parse import unquote

from . import annotations, store, timeline

WEB = resources.files(__package__) / "web"  # every page's HTML, CSS and JS modules
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".png": "image/png"}
CHUNK = 512 << 10  # bytes per range response: small, so every response finishes and frees its connection
# (Firefox stops reading a video once it has a frame; a big response would hold one of its 6 connections)


PREVIEWS = "silver/previews"  # in the store
PREVIEW_W = 480  # sharp in a card, light enough for many players at once


def preview(src):
    """A small H.264 copy of a clip with the same timeline, made once: iPhone 4K HEVC doesn't play in
    every browser (Firefox), and a page of 4K players is too heavy anyway. Keyed by size, so a changed
    source gets a new preview."""
    file = timeline.source(src)
    dst = timeline.source(PREVIEWS) / f"{file.stem}-{file.stat().st_size}.mp4"
    if dst.exists():
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".part.mp4")
    video = ["-vf", f"scale={PREVIEW_W}:-2,fps=30", "-g", "15", "-an", "-movflags", "+faststart"]  # key every 0.5 s
    hardware, portable = ["-c:v", "h264_videotoolbox", "-b:v", "2500k"], ["-c:v", "libx264", "-crf", "26"]
    for encoder in (hardware, portable):
        done = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(file), *video, *encoder, str(tmp)])
        if done.returncode == 0:  # the hardware encoder (macOS) first, else the portable one
            return tmp.replace(dst)
    return file  # no preview: the original still plays in some browsers


CHANGED = "this shoot was changed elsewhere (the app's Clips tab, Claude or another account): reload to see it"


def version(path):
    """The annotation file as this page read it: a save over a newer file would undo someone's change."""
    return hashlib.sha1(annotations.folder.path(path).read_bytes()).hexdigest()


class Review(BaseHTTPRequestHandler):
    path_: Path  # the annotation file (`path` is taken: it is the request path), set by `handler`
    clips: dict  # src -> the file served for it; only these are ever served

    def log_message(self, *args):  # quiet: the terminal shows the address, not every request
        pass

    def reply(self, code, body, kind, headers=()):
        self.send_response(code)
        no_store = ("Cache-Control", "no-store")  # a reload always shows the saved state
        for header in [("Content-Type", kind), ("Content-Length", str(len(body))), no_store, *headers]:
            self.send_header(*header)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser dropped a video range it no longer needs (seek, scroll): normal

    def page(self, name):
        """Serve one file of the web folder by its bare name; False if there is no such page file."""
        file = WEB / name
        if "/" in name or Path(name).suffix not in TYPES or not file.is_file():
            return False
        self.reply(200, file.read_bytes(), TYPES[Path(name).suffix])
        return True

    def from_here(self):
        """Only the page itself may change files: a JSON content type forces a CORS preflight that
        other sites can't pass, and a foreign Origin is refused outright."""
        origin = self.headers.get("Origin")
        same = origin in (None, f"http://{self.headers.get('Host')}")
        if same and self.headers.get("Content-Type", "").startswith("application/json"):
            return True
        self.reply(403, b"only this page may do this", "text/plain")
        return False

    def do_GET(self):
        if self.path == "/":
            self.page("review.html")
        elif self.path == "/data":
            data = {"annotations": annotations.load(self.path_), "lessons": annotations.lessons()}
            data["projects"], data["version"] = store.projects(), version(self.path_)
            self.reply(200, json.dumps(data).encode(), "application/json")
        elif self.path.startswith("/clip/"):
            self.clip(unquote(self.path.removeprefix("/clip/")))
        elif not self.page(self.path[1:]):
            self.reply(404, b"not found", "text/plain")

    def do_POST(self):
        if not self.from_here():
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body.get("version") != version(self.path_):  # the app, Claude or another account saved it since
            return self.reply(409, CHANGED.encode(), "text/plain")
        try:
            annotations.save(self.path_, body["annotations"], body["lessons"])
        except ValueError as error:
            return self.reply(400, str(error).encode(), "text/plain")
        self.reply(200, json.dumps({"version": version(self.path_)}).encode(), "application/json")

    def clip(self, src):
        if src not in self.clips:
            return self.reply(404, b"not a clip of this shoot", "text/plain")  # never serve other files
        self.send_file(self.clips[src])

    def send_file(self, file, kind="video/mp4"):
        """One range of a file: video players seek by asking for ranges."""
        size = file.stat().st_size
        asked = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        start = int(asked[1]) if asked else 0
        end = min(int(asked[2]) if asked and asked[2] else size - 1, start + CHUNK - 1, size - 1)
        with file.open("rb") as f:
            f.seek(start)
            body = f.read(end - start + 1)
        ranges = [("Accept-Ranges", "bytes"), ("Content-Range", f"bytes {start}-{end}/{size}")]
        self.reply(206, body, kind, ranges)  # iPhone .MOV is MP4-compatible; browsers play it as such


def handler(path, clips=None):
    srcs = {s["src"] for s in annotations.load(path)["segments"]}
    return type("Review", (Review,), {"path_": path, "clips": clips or {s: timeline.source(s) for s in srcs}})


def serve(path, port=8771):
    srcs = sorted({s["src"] for s in annotations.load(path)["segments"]})
    clips = {}
    for i, src in enumerate(srcs, 1):
        print(f"\rpreviews {i}/{len(srcs)} {src}   ", end="", flush=True)
        clips[src] = preview(src)
    print()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", int(port)), handler(Path(path), clips))
    except OSError:  # the port is taken (another app): any free one will do, the browser is opened for you
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler(Path(path), clips))
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"review {path} at {url}  (Ctrl-C to stop; every change is saved)", flush=True)
    webbrowser.open(url)
    server.serve_forever()
