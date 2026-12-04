"""The studio: one local page for the whole job. Drop clips in, talk to Claude, watch versions.

The chat runs Claude Code headless in this repo, so it follows the same skills, rules and decisions
as any other session; the page only shows what is on disk and passes messages along. It listens on
127.0.0.1 only and refuses requests from other sites, because a chat message can run commands."""

import json
import mimetypes
import os
import subprocess
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from urllib.parse import unquote

from . import projects, review

PAGE = resources.files(__package__) / "studio.html"
VIDEO = {".mov", ".mp4", ".m4v"}
SHOWN = VIDEO | {".jpg", ".jpeg", ".png"}
BRIEF = """You are the editor in the touro-shorts studio, a chat page for capoeira editors who
don't know video tools. Touro is the player on camera. Use the capoeira-shorts skill for every edit.
- New clips arrive in in/. Look at frames, say what each clip shows (movement, take quality), and
  guess which video the user wants. Say your guess and ask before you annotate, cut or render.
- Offer 2 or 3 concrete alternatives when the request is open. Point out mistakes early (shaky or
  cut-off takes, a repeated step, a step that doesn't land clean).
- Keep replies short and plain: the user reads them on a page, not in a terminal.
- Name every render and cover by its repo path (projects/<p>/out/<file>), so the page shows it.
- Never delete versions or clips, archive, or touch git unless the user asks in this chat."""
TOOLS = ["Read", "Glob", "Grep", "Edit", "Write", "Skill", "Bash(uv run touro-shorts:*)", "Bash(ffmpeg:*)"]
TOOLS += ["Bash(ffprobe:*)", "Bash(ls:*)", "Bash(mkdir:*)"]  # nothing else runs: no git, no rm


def shown(rel):
    """Whether a repo-relative path is one the page may show: a clip in the inbox or a project's
    clip, render or cover. Nothing else on disk is ever served."""
    parts = Path(rel).parts
    inbox = len(parts) == 2 and parts[0] == "in"
    project = len(parts) == 4 and parts[0] == str(projects.ROOT) and parts[2] in ("in", "out")
    return (inbox or project) and ".." not in parts and Path(rel).suffix.lower() in SHOWN


def files(folder):
    """Newest first, so the latest version is on top; work in progress (.part, .timeline) is hidden."""
    found = [f for f in folder.glob("*") if f.suffix.lower() in SHOWN and ".part" not in f.name]
    found = [f for f in found if ".timeline" not in f.name]
    return [str(f) for f in sorted(found, key=lambda f: f.stat().st_mtime, reverse=True)]


def state():
    return {
        "inbox": files(Path("in")),
        "shoots": sorted(p.stem for p in Path("annotations").glob("*.json") if p.stem != "lessons"),
        "projects": [
            {"name": p.name, "edits": sorted(e.name for e in p.glob("*.json")), "out": files(p / "out")}
            for p in sorted(projects.ROOT.glob("*"))
            if p.is_dir()
        ],
    }


def events(line):
    """The page's view of one line of Claude's stream: its words, the tools it runs, the end."""
    event = json.loads(line)
    if event.get("type") == "result":
        return [{"done": event.get("result", ""), "session": event.get("session_id")}]
    if event.get("type") != "assistant":
        return []
    out = []
    for block in event["message"].get("content", []):
        if block.get("type") == "text":
            out.append({"text": block["text"]})
        elif block.get("type") == "tool_use":
            detail = block["input"].get("command") or block["input"].get("file_path") or ""
            out.append({"tool": f"{block['name']} {detail}".strip()})
    return out


class Studio(review.Review):
    session: dict  # the chat's Claude session id, shared by every request of this server

    def from_here(self):
        """Only this page may post: a JSON content type forces a CORS preflight that other sites
        can't pass, and a foreign Origin is refused outright."""
        origin = self.headers.get("Origin")
        same = origin in (None, f"http://{self.headers.get('Host')}")
        if same and self.headers.get("Content-Type", "").startswith("application/json"):
            return True
        self.reply(403, b"only the studio page may do this", "text/plain")
        return False

    def do_GET(self):
        if self.path == "/":
            self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/state":
            self.reply(200, json.dumps(state()).encode(), "application/json")
        elif self.path.startswith("/file/") and shown(rel := unquote(self.path.removeprefix("/file/"))):
            kind = mimetypes.guess_type(rel)[0] or "video/mp4"
            if kind.startswith("video") or Path(rel).suffix.lower() == ".mov":
                self.send_file(Path(rel))  # ranges, so players can seek
            else:
                self.reply(200, Path(rel).read_bytes(), kind)
        else:
            self.reply(404, b"not found", "text/plain")

    def do_POST(self):
        if not self.from_here():
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/chat":
            self.chat(str(body["message"]))
        elif self.path == "/review" and body.get("shoot") in state()["shoots"]:
            # shortcut: every click starts another review server on a free port; fine for one user
            threading.Thread(target=review.serve, args=(f"annotations/{body['shoot']}.json",), daemon=True).start()
            self.reply(200, b"opening", "text/plain")
        else:
            self.reply(404, b"not found", "text/plain")

    def do_PUT(self):
        """Upload one clip into the inbox. Never overwrites: a second IMG_7183.MOV is refused."""
        if not self.from_here():
            return
        name = Path(unquote(self.path.removeprefix("/upload/"))).name
        dst = Path("in") / name
        if not self.path.startswith("/upload/") or name.startswith(".") or dst.suffix.lower() not in VIDEO:
            return self.reply(400, b"only .mov/.mp4/.m4v clips", "text/plain")
        if dst.exists():
            return self.reply(409, f"{dst} is already in the inbox".encode(), "text/plain")
        dst.parent.mkdir(exist_ok=True)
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

    def chat(self, message):
        """Stream Claude's answer as one JSON object per line while it works (edits take minutes)."""
        command = ["claude", "-p", message, "--output-format", "stream-json", "--verbose"]
        command += ["--append-system-prompt", BRIEF, "--permission-mode", "acceptEdits", "--allowedTools", *TOOLS]
        if self.session.get("id"):
            command += ["--resume", self.session["id"]]
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}  # the studio may be started by Claude
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env) as run:
            for line in run.stdout or []:
                try:
                    found = events(line)
                except json.JSONDecodeError:
                    found = [{"tool": line.strip()}]  # an error message, not an event: show it as is
                for event in found:
                    self.session["id"] = event.get("session") or self.session.get("id")
                    self.wfile.write((json.dumps(event) + "\n").encode())
                    self.wfile.flush()
        self.close_connection = True


def handler():
    return type("Studio", (Studio,), {"session": {}})


def serve(port=8770):
    try:
        server = ThreadingHTTPServer(("127.0.0.1", int(port)), handler())
    except OSError:  # the port is taken: any free one will do, the browser is opened at it
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler())
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"studio at {url}  (Ctrl-C to stop)", flush=True)
    webbrowser.open(url)
    server.serve_forever()
