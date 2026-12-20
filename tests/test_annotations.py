"""Annotations: committed files are valid, edits cut only kept footage, the review server saves."""

import copy
import json
import shutil
import subprocess
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
from PIL import Image

from touro_shorts import annotations, models, projects, review

ROOT = Path(__file__).parent / "store"
FILES = sorted((ROOT / "silver/annotations").glob("[0-9]*.json"))
SHOOT = {
    "shoot": "t",
    "segments": [
        {"src": "in/a.mov", "start": 1.0, "end": 4.0, "label": "move", "verdict": "keep"},
        {"src": "in/a.mov", "start": 5.0, "end": 8.0, "label": "fail", "verdict": "reject", "reason": "about to fall"},
    ],
}


@pytest.mark.parametrize("path", FILES, ids=[p.name for p in FILES])
def test_annotation_file_is_valid(path):
    assert annotations.problems(json.loads(path.read_text())) == []


def test_lessons_are_rules():
    assert annotations.lesson_problems(json.loads((ROOT / "silver/annotations/lessons.json").read_text())) == []


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.update(label="kick"),
        lambda s: s.update(verdict="maybe"),
        lambda s: s.update(start=9.0),
        lambda s: s.update(label="count"),  # a count says which number
        lambda s: s.update(colour="red"),
    ],
)
def test_broken_segment_is_caught(change):
    data = copy.deepcopy(SHOOT)
    change(data["segments"][0])
    assert annotations.problems(data)


def test_cuts_only_inside_kept_segments():
    assert annotations.cut_problems([{"src": "in/a.mov", "start": 1.5, "end": 3.0}], SHOOT) == []
    assert annotations.cut_problems([{"src": "in/a.mov", "start": 5.5, "end": 7.0}], SHOOT)  # rejected
    assert annotations.cut_problems([{"src": "in/a.mov", "start": 3.0, "end": 5.0}], SHOOT)  # runs past the keep


def test_edit_naming_annotations_is_checked(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))  # the data folder is the temp folder
    Path("shoot.json").write_text(json.dumps(SHOOT))
    edit = {"type": "sequence", "clips": [{"src": "in/a.mov", "start": 1.0, "end": 4.0}], "output": "out/x.mp4"}
    edit["annotations"] = "shoot.json"
    assert models.problems(edit) == []
    edit["clips"][0].update(start=5.0, end=7.0)
    assert any("kept annotation" in p for p in models.problems(edit))


def kept(start, end, **label):
    return {"src": "in/s.mov", "start": start, "end": end, "verdict": "keep", "label": "count", **label}


COUNTED = {"shoot": "t", "segments": [kept(1.0, 1.8, count=1), kept(5.0, 5.8, count=2), kept(1.0, 9.0, label="move")]}
STEPS = [
    {"src": "in/s.mov", "intro": [1.0, 1.8], "start": 2.0, "end": 4.7, "count": 1},
    {"src": "in/s.mov", "intro": [5.0, 5.8], "start": 6.0, "end": 8.7, "count": 2},
]


@pytest.mark.parametrize(
    "steps, expected",
    [
        (STEPS[:1], 'no step has "count": 2'),  # Touro showed 2, the edit stopped at 1
        ([{**STEPS[0], "end": 6.5}], "holds Touro's count 2"),  # negativa e rolê: step 5 under the step 4 card
        ([STEPS[0], {**STEPS[1], "intro": [1.0, 1.8]}], "not a kept count"),  # step 2 cut on the "1" fingers
    ],
)
def test_step_numbers_match_the_annotated_counts(steps, expected):
    assert annotations.count_problems(STEPS, COUNTED) == []
    found = annotations.count_problems(steps, COUNTED)
    assert any(expected in message for message in found), found


def test_candidates_merge_overlapping_peaks():
    data = {"shoot": "t", "segments": []}
    assert annotations.add_candidates(data, "in/b.mov", [2.0, 3.0, 9.0], 10.0) == 2
    assert [(s["start"], s["end"]) for s in data["segments"]] == [(0.6, 4.3), (7.6, 10.0)]
    assert annotations.add_candidates(data, "in/b.mov", [5.0], 10.0) == 0  # already covered: left alone


def test_a_whole_clip_note_still_gets_candidates():
    note = {"src": "in/c.mov", "start": 0, "end": 10.0, "label": "", "note": "Touro: aú, full move"}
    data = {"shoot": "t", "segments": [note]}
    assert annotations.add_candidates(data, "in/c.mov", [2.0, 8.0], 10.0) == 2, "the note says what, not where"
    data["segments"][1]["label"] = "move"  # one picked take covers its own span only
    assert annotations.add_candidates(data, "in/c.mov", [2.0, 8.0], 10.0) == 0, "run twice, nothing doubles"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_sheet_shows_every_second_of_a_clip(tmp_path, monkeypatch):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    clip = "in/p.mov"  # 13 s of portrait footage: one full row of 12 and one frame on the next
    (tmp_path / "in").mkdir()
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=13", tmp_path / clip],
        check=True,
    )
    page = Image.open(annotations.sheet(clip))
    assert page.size == (annotations.SHEET_COLS * annotations.SHEET_W, 2 * annotations.SHEET_H)
    assert max(page.getpixel((annotations.SHEET_W + 40, annotations.SHEET_H + 100))) < 20, "no 14th frame"


def test_review_server_serves_and_saves(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))  # the data folder is the temp folder
    Path("in").mkdir()
    Path("in/a.mov").write_bytes(b"0123456789")
    annotations.save("shoot.json", SHOOT, [])
    server = ThreadingHTTPServer(("127.0.0.1", 0), review.handler(Path("shoot.json")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        state = json.load(urllib.request.urlopen(url + "/data"))
        clip = urllib.request.urlopen(urllib.request.Request(url + "/clip/in%2Fa.mov", headers={"Range": "bytes=2-4"}))
        assert clip.status == 206 and clip.read() == b"234"
        state["annotations"]["segments"][1]["verdict"] = "keep"
        state["lessons"] = [{"rule": "no loose moves"}]
        page = {"Content-Type": "application/json"}  # only the page itself may save
        urllib.request.urlopen(urllib.request.Request(url + "/data", json.dumps(state).encode(), page))
        with pytest.raises(urllib.error.HTTPError):  # a form on another site
            urllib.request.urlopen(url + "/data", data=json.dumps(state).encode())
        assert b"review.js" in urllib.request.urlopen(url).read()
        assert b"import" in urllib.request.urlopen(url + "/review.js").read()
        assert annotations.load("shoot.json")["segments"][1]["verdict"] == "keep"
        assert annotations.lessons() == [{"rule": "no loose moves"}]
        with pytest.raises(urllib.error.HTTPError):  # only the shoot's own clips are served
            urllib.request.urlopen(url + "/clip/..%2Fsecret")
    finally:
        server.shutdown()


@pytest.mark.parametrize("field", ["score", "estimate"])
@pytest.mark.parametrize("value", [0, 6, 3.5, "good"])
def test_scores_are_one_to_five(field, value):
    data = copy.deepcopy(SHOOT)
    data["segments"][0][field] = value
    assert annotations.problems(data)
    data["segments"][0][field] = 4
    assert annotations.problems(data) == []


def test_sort_moves_tagged_clips_into_their_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))  # the store is the temp folder
    monkeypatch.setattr(projects.layers.timeline, "duration", lambda f: 1.0)
    Path("bronze/inbox").mkdir(parents=True)
    for name in ("a.mov", "b.mov", "c.mov"):
        Path("bronze/inbox", name).write_bytes(b"clip")
    shoot = copy.deepcopy(SHOOT)
    for seg in shoot["segments"]:
        seg["src"] = "bronze/inbox/a.mov"
    shoot["segments"][0]["project"] = "armada"  # a.mov: kept and tagged
    shoot["segments"] += [
        {
            "src": "bronze/inbox/b.mov",
            "start": 0.0,
            "end": 1.0,
            "project": "ginga",
            "verdict": "reject",
        },  # rejected: stays
        {"src": "bronze/inbox/c.mov", "start": 0.0, "end": 1.0},  # no project yet: stays in the inbox
    ]
    Path("silver/annotations").mkdir(parents=True)
    annotations.save("silver/annotations/t.json", shoot, [])
    Path("gold/armada/edits").mkdir(parents=True)
    edit = '{"clips": [{"src": "bronze/inbox/a.mov"}]}'
    Path("gold/armada/edits/261204-armada.json").write_text(edit)
    projects.sort("silver/annotations/t.json")
    assert Path("bronze/armada/a.mov").exists() and not Path("bronze/inbox/a.mov").exists()
    assert Path("bronze/inbox/b.mov").exists() and Path("bronze/inbox/c.mov").exists()
    assert annotations.load("silver/annotations/t.json")["segments"][0]["src"] == "bronze/armada/a.mov"
    assert "bronze/armada/a.mov" in Path("gold/armada/edits/261204-armada.json").read_text()
    assert json.loads(Path("bronze/armada/delivery.json").read_text())["clips"]["a.mov"]["seconds"] == 1.0


def test_project_is_a_folder_name():
    data = copy.deepcopy(SHOOT)
    data["segments"][0]["project"] = "Queixada com martelo"
    assert annotations.problems(data)
    data["segments"][0]["project"] = "queixada-com-martelo"
    assert annotations.problems(data) == []
