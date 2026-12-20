"""The mock world the app's feature scenarios run in: a shoot in the store (the shared Drive folder),
a simulated Claude, and the claude.ai services a friend or the desktop app would have (tests/features/)."""

import base64
import contextlib
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from touro_shorts import cli

SHOOT = "261218"
ARMADA, AU = "261218-armada", "261218-au"
RENDER = f"gold/{ARMADA}/armada-hook-v2.mp4"  # the render the simulated Claude names


def clip(folder):
    """A one-second vertical clip with sound, made once per test session: real enough to cut and play."""
    file = folder / "clip.mp4"
    if not file.exists():
        sources = ["-f", "lavfi", "-i", "testsrc=size=180x320:rate=30", "-f", "lavfi", "-i", "sine"]
        codecs = ["-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(file)]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *sources, *codecs], check=True)
    return file.read_bytes()


def segment(start, end, verdict):
    src = f"bronze/{ARMADA}/IMG_9002.MOV"
    return {
        "src": src,
        "start": start,
        "end": end,
        "label": "move",
        "move": "armada",
        "verdict": verdict,
        "project": ARMADA,
    }


def shoot(root, video):
    """Two projects: armada (a clip, two segments, two versions and a cover) and au (a clip only);
    one clip in the inbox."""
    data = root / "store"
    files = {
        "bronze/inbox/IMG_9001.MOV": video,
        f"bronze/{ARMADA}/IMG_9002.MOV": video,
        f"gold/{ARMADA}/armada-hook-v1.mp4": video,
        f"gold/{ARMADA}/armada-hook-cover-v1.jpg": jpeg(),
        f"gold/{ARMADA}/armada-hook-v2.mp4": video + b"\0",  # another version: other bytes
        f"bronze/{AU}/IMG_9003.MOV": video,
    }
    for i, (rel, body) in enumerate(files.items()):
        (data / rel).parent.mkdir(parents=True, exist_ok=True)
        (data / rel).write_bytes(body)
        os.utime(data / rel, (time.time() - 100 + i,) * 2)  # listed newest first: the order above
    segments = [segment(0.1, 0.6, "keep"), segment(0.5, 0.9, "reject")]
    (data / f"silver/annotations/{SHOOT}.json").parent.mkdir(parents=True)
    (data / f"silver/annotations/{SHOOT}.json").write_text(json.dumps({"shoot": SHOOT, "segments": segments}))
    (data / "store.json").write_text('{"version": 1}')
    return data


def jpeg():
    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (108, 192), "gold").save(out, "JPEG")
    return out.getvalue()


class Claude:
    """The chat's Claude, simulated: it answers every message with a line that names a render."""

    def __init__(self):
        self.asked, self.delay, self.missing, self.signed_out, self.logins = [], 0.0, False, False, 0
        self.names = RENDER

    def __call__(self, message, session=None):
        self.asked.append(message)
        if self.missing:  # what Popen raises when the claude command isn't installed
            raise FileNotFoundError("claude is not installed")
        time.sleep(self.delay)
        if self.signed_out:  # what studio.events makes of Claude Code's answer when its login is gone
            yield {"text": "Failed to authenticate: OAuth session expired and could not be refreshed"}
            yield {"text": "Claude isn't signed in on this computer.", "login": True}
            return
        yield {"text": f"Here it is: {self.names}"}
        yield {"done": "ok", "session": "s1"}

    def login(self):  # the browser sign-in, finished at once
        self.logins += 1
        self.signed_out = False
        return "Login successful"


def files(folder):
    """Every file under a folder, by its path inside it; the archive's own manifests left out."""
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != "manifest.json"}


class Desktop:
    """The installed app's disk and shell, as the Claude desktop app gives them to the page: the
    home folder is a temporary one, and `touro-shorts` runs in this process (tests/fake_claude.js)."""

    def __init__(self, home):
        self.home = home

    def where(self, path):
        return Path(str(self.home) + path[1:] if path.startswith("~") else path)

    def readdir(self, path):
        return [{"name": p.name, "isDirectory": p.is_dir()} for p in self.where(path).iterdir()]

    def exists(self, path):
        return self.where(path).exists()

    def realpath(self, path):
        return str(self.where(path).resolve())

    def read(self, path):
        return base64.b64encode(self.where(path).read_bytes()).decode()

    def size(self, path):
        return self.where(path).stat().st_size

    def write(self, path, body):
        self.where(path).write_bytes(base64.b64decode(body))

    def mkdir(self, path):
        self.where(path).mkdir(parents=True, exist_ok=True)

    def rename(self, src, dst):
        self.where(src).rename(self.where(dst))

    @staticmethod
    def run(args, given):
        """One `touro-shorts` command as the app's login shell runs it: its exit code, output and error."""
        out, err, code = io.StringIO(), io.StringIO(), 0
        argv, stdin = sys.argv, sys.stdin
        sys.argv, sys.stdin = ["touro-shorts", *args], io.StringIO(given)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                cli.main()
        except SystemExit as stop:
            code = 0 if stop.code in (None, 0) else 1
            err.write("" if isinstance(stop.code, int | None) else str(stop.code))
        except Exception as error:  # a crash: the process ends with its traceback's last line
            code = 1
            err.write(f"{type(error).__name__}: {error}")
        finally:
            sys.argv, sys.stdin = argv, stdin
        return {"code": code, "out": out.getvalue(), "err": err.getvalue()}

    def expose(self, page):
        calls = {
            "readdir": self.readdir,
            "exists": self.exists,
            "realpath": self.realpath,
            "readFile": self.read,
            "size": self.size,
            "writeFile": self.write,
            "mkdir": self.mkdir,
            "rename": self.rename,
            "run": self.run,
        }
        for name, call in calls.items():
            page.expose_function(f"__desk_{name}", call)
