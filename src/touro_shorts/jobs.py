"""Jobs: the platform's history. Every processing step (ingest, cut, render, share, remove) is one
line in a log: what ran, for which project, who ran it, when, and how it ended. The logs sit in the
store, so every account that syncs it sees the same history. Each account and computer writes only its
own log (jobs/<who>@<computer>.jsonl): two accounts appending to one file through Drive at once would
leave Drive's conflict copies, and lines lost. An older store's single jobs.jsonl is still read."""

import contextlib
import getpass
import io
import json
import os
import socket
import time

from . import data

LOGGED = {"slice", "segment", "share", "drop", "render", "thumbnail", "sort", "clean", "archive", "migrate"}


OLD = "jobs.jsonl"  # the one shared log before each account had its own
TAIL = 1 << 16  # bytes read from the end of each log: far more than the newest jobs the app shows


def log():
    return data.path(f"jobs/{getpass.getuser()}@{socket.gethostname().split('.')[0]}.jsonl")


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


def tail(file):
    """The last whole lines of a log, without reading a history that only grows."""
    with file.open("rb") as f:
        start = max(0, f.seek(0, os.SEEK_END) - TAIL)
        f.seek(start)
        lines = f.read().decode(errors="replace").splitlines()
    return lines[1:] if start else lines  # read from the middle: the first line is cut


def recent(n=60):
    """The newest jobs first, from every account's log."""
    logs = [data.path(OLD), *data.path("jobs").glob("*.jsonl")]
    found = []
    for file in logs:
        if file.is_file():
            found += [json.loads(line) for line in tail(file)[-n:] if line.strip()]
    # newest first; jobs started in the same second keep their log's order, the later one first
    return sorted(reversed(found), key=lambda job: job.get("started", ""), reverse=True)[:n]
