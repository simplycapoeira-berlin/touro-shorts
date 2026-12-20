"""Load: the app on a big store, a Drive folder that keeps changing, and several accounts at once.
On Google Drive every look at a file can cost a round trip, so these count looks, not seconds: a
budget that holds here holds on any computer, and a change that breaks one shows in the pull request."""

import collections
import io
import json
import os
import threading

import pytest

from touro_shorts import jobs, store, studio

PROJECTS, VERSIONS, SHOOTS = 40, 30, 10


@pytest.fixture
def big(tmp_path, monkeypatch):
    """40 projects with raw clips, cut pieces and 30 versions each, annotated over 10 shoots."""
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    labels = collections.defaultdict(list)
    for i in range(PROJECTS):
        name = f"2612{i:02d}-move-{i}"
        for layer, count, ext in (("bronze", 8, ".MOV"), ("silver", 12, ".mp4"), ("gold", VERSIONS, ".mp4")):
            (tmp_path / layer / name).mkdir(parents=True)
            for k in range(count):
                (tmp_path / layer / name / f"{name}-v{k}{ext}").write_bytes(b"x")
        (tmp_path / "gold" / name / "edits").mkdir()
        (tmp_path / "gold" / name / "edits" / f"{name}.json").write_text("{}")
        (tmp_path / "silver" / name / "segments.json").write_text("[]")
        seg = {"src": f"bronze/{name}/{name}-v0.MOV", "start": 0, "end": 1, "verdict": "keep", "project": name}
        labels[i % SHOOTS].append(seg)
    (tmp_path / "silver/annotations").mkdir()
    for shoot, segs in labels.items():
        (tmp_path / f"silver/annotations/2612{shoot:02d}.json").write_text(json.dumps({"segments": segs}))
    old = json.dumps({"job": "render", "started": "2026-12-01T10:00:00"}) + "\n"
    (tmp_path / "jobs.jsonl").write_text(old * 9000)  # an older store's one long shared log
    return tmp_path


def looks(monkeypatch, call):
    """How often call looks at the disk: files opened, files looked at, folders listed."""
    count = collections.Counter()
    for module, name in ((os, "stat"), (os, "scandir"), (io, "open")):
        real = getattr(module, name)

        def counted(*args, _real=real, _name=name, **kwargs):
            count[_name] += 1
            return _real(*args, **kwargs)

        monkeypatch.setattr(module, name, counted)
    call()
    monkeypatch.undo()
    return count


def test_the_app_reads_each_file_once(big, monkeypatch):
    count = looks(monkeypatch, studio.state)
    assert count["open"] <= PROJECTS + SHOOTS + 2, "each annotation once, not once per project"
    shown = PROJECTS * (8 + 12 + VERSIONS + 1)
    assert count["stat"] <= shown + PROJECTS * 4, "about one look per file the page lists"


def test_the_stamp_lists_folders_and_skips_videos(big, monkeypatch):
    count = looks(monkeypatch, store.stamp)
    folders = 3 + PROJECTS * 4 + 2  # the layers, each project's folders and edits/, annotations, jobs
    assert count["scandir"] <= folders and count["stat"] <= 1, count  # a render is never looked at by itself


def test_a_shoot_synced_in_file_by_file_is_one_update(big, monkeypatch, capsys):
    """Drive brings a shoot in over several looks: the app hears once it holds still, not per clip."""
    arriving = [f"bronze/inbox/IMG_{i}.MOV" for i in range(12)]
    (big / "bronze/inbox").mkdir()
    looked = []

    def sleep(_seconds):
        looked.append(1)
        if arriving:  # four clips land between each look and the next
            for _ in range(4):
                (big / arriving.pop()).write_bytes(b"clip")
        elif len(looked) > 6:
            raise KeyboardInterrupt

    monkeypatch.setattr(studio.time, "sleep", sleep)
    with pytest.raises(KeyboardInterrupt):
        studio.watch()
    sent = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(sent) == 2, "what the store held at the start, then the shoot once it was all in"
    assert sorted(sent[-1]["state"]["inbox"]) == sorted(f"bronze/inbox/IMG_{i}.MOV" for i in range(12))


def test_a_store_that_never_stops_changing_still_updates(big, monkeypatch, capsys):
    clock, looked = [0.0], []

    def sleep(seconds):
        clock[0] += seconds
        looked.append(1)
        (big / f"gold/261200-move-0/new-{len(looked)}.mp4").write_bytes(b"x")  # a change before every look
        if clock[0] > 3 * studio.BUSY:
            raise KeyboardInterrupt

    monkeypatch.setattr(studio.time, "sleep", sleep)
    monkeypatch.setattr(studio.time, "time", lambda: clock[0])
    with pytest.raises(KeyboardInterrupt):
        studio.watch()
    sent = capsys.readouterr().out.splitlines()
    assert 3 <= len(sent) <= 5, "every BUSY seconds, not every look"


def test_accounts_write_their_own_logs_and_see_each_others(big, monkeypatch):
    """Two accounts run jobs at the same time; through Drive, one shared file would end in conflict copies."""
    who = threading.local()
    monkeypatch.setattr(jobs.getpass, "getuser", lambda: who.name)

    def account(name):
        who.name = name
        for i in range(40):
            jobs.run("slice", lambda _project: None, f"{name}-{i}")

    workers = [threading.Thread(target=account, args=(n,)) for n in ("touro", "nego")]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    assert len(list((big / "jobs").glob("*.jsonl"))) == 2, "one log per account and computer"
    seen = {tuple(job["args"]) for job in jobs.recent(200) if job["job"] == "slice"}
    assert len(seen) == 80, "no line lost, every account's jobs in one history"


def test_the_history_reads_only_its_end(big):
    newest = jobs.recent()
    assert len(newest) == 60 and all(job["job"] == "render" for job in newest)
    with (big / "jobs.jsonl").open("a") as log:
        log.write(json.dumps({"job": "share", "started": "2026-12-02T10:00:00"}) + "\n")
    assert jobs.recent()[0]["job"] == "share", "the newest line, from the end of a long log"
