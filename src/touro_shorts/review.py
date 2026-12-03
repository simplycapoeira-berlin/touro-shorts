"""The review page: watch every annotated segment, keep or reject it, trim it, leave directions
for Claude and turn rejection reasons into lessons. A local server on 127.0.0.1 plays the raw
clips in place and saves every change straight into the annotation files; nothing is uploaded."""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from urllib.parse import unquote

from . import annotations, timeline

PAGE = resources.files(__package__) / "review.html"
CHUNK = 8 << 20  # bytes per range response: the browser asks again for more, seeking stays fast


class Review(BaseHTTPRequestHandler):
    path_: Path  # the annotation file (`path` is taken: it is the request path), set by `handler`

    def log_message(self, *args):  # quiet: the terminal shows the address, not every request
        pass

    def reply(self, code, body, kind, headers=()):
        self.send_response(code)
        for header in [("Content-Type", kind), ("Content-Length", str(len(body))), *headers]:
            self.send_header(*header)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser dropped a video range it no longer needs (seek, scroll): normal

    def do_GET(self):
        if self.path == "/":
            self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/data":
            data = {"annotations": annotations.load(self.path_), "lessons": annotations.lessons()}
            self.reply(200, json.dumps(data).encode(), "application/json")
        elif self.path.startswith("/clip/"):
            self.clip(unquote(self.path.removeprefix("/clip/")))
        else:
            self.reply(404, b"not found", "text/plain")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try:
            annotations.save(self.path_, body["annotations"], body["lessons"])
        except ValueError as error:
            return self.reply(400, str(error).encode(), "text/plain")
        self.reply(200, b"saved", "text/plain")

    def clip(self, src):
        if src not in {s["src"] for s in annotations.load(self.path_)["segments"]}:
            return self.reply(404, b"not a clip of this shoot", "text/plain")  # never serve other files
        file = timeline.source(src)
        size = file.stat().st_size
        asked = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        start = int(asked[1]) if asked else 0
        end = min(int(asked[2]) if asked and asked[2] else size - 1, start + CHUNK - 1, size - 1)
        with file.open("rb") as f:
            f.seek(start)
            body = f.read(end - start + 1)
        ranges = [("Accept-Ranges", "bytes"), ("Content-Range", f"bytes {start}-{end}/{size}")]
        self.reply(206, body, "video/mp4", ranges)  # iPhone .MOV is MP4-compatible; browsers play it as such


def handler(path):
    return type("Review", (Review,), {"path_": path})


def serve(path, port=8765):
    server = ThreadingHTTPServer(("127.0.0.1", int(port)), handler(Path(path)))
    print(f"review {path} at http://127.0.0.1:{port}  (Ctrl-C to stop; every change is saved)")
    server.serve_forever()
