"""Jobs: the platform's history. Every processing step (ingest, cut, render, share, remove) is one
line in jobs.jsonl: what ran, for which project, who ran it, when, and how it ended. The log sits
in the shared Drive, so every account that syncs it sees the same history, and in the data folder
when this computer has no Drive."""

import contextlib
import getpass
import io
import json
import time

from . import data, layers

LOGGED = {"push", "slice", "segment", "share", "drop", "collect", "render", "thumbnail", "sort", "clean", "archive"}


def log():
    folder = layers.root()
    return folder / "jobs.jsonl" if folder else data.path("jobs.jsonl")


def run(name, step, *args):
    """Run a step, echo what it prints, and record it; a step that stops is recorded as failed."""
    if name not in LOGGED:
        return step(*args)
    out, started, status = io.StringIO(), time.time(), "done"
    try:
        with contextlib.redirect_stdout(out):
            step(*args)
    except (SystemExit, Exception) as stop:
        status, out = "failed", io.StringIO(f"{out.getvalue()}{stop}")
        raise
    finally:
        print(out.getvalue(), end="")
        line = {"job": name, "args": list(args), "who": getpass.getuser(), "status": status}
        line["started"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(started))
        line["seconds"] = round(time.time() - started, 1)
        line["output"] = out.getvalue().strip()[-300:]
        file = log()
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("a") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")


def recent(n=60):
    """The newest jobs first."""
    file = log()
    lines = file.read_text().splitlines() if file.is_file() else []
    return [json.loads(line) for line in reversed(lines[-n:]) if line.strip()]
