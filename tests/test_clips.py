"""Silver: kept segments become cut pieces with segments.json; changing a segment in the app cuts
silver again, and the platform's history records every step."""

import json
import subprocess

import pytest

from touro_shorts import annotations, clips, jobs, layers


@pytest.fixture
def shoot(monkeypatch, tmp_path):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path / "store"))
    raw = tmp_path / "store/bronze/armada/IMG_1.MOV"
    raw.parent.mkdir(parents=True)
    make = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=180x320:rate=10", "-t", "4", str(raw)]
    subprocess.run(make, check=True)
    seg = {"src": "bronze/armada/IMG_1.MOV", "label": "move", "project": "armada"}
    segments = [
        {**seg, "start": 0.5, "end": 1.5, "verdict": "keep"},
        {**seg, "start": 2, "end": 3, "verdict": "reject"},
    ]
    (tmp_path / "store/silver/annotations").mkdir(parents=True)
    (tmp_path / "store/silver/annotations/261201.json").write_text(
        json.dumps({"shoot": "261201", "segments": segments})
    )
    return tmp_path / "store/silver/armada"


def test_slice_cuts_only_kept_segments_into_silver(shoot):
    clips.slice("armada")
    assert sorted(f.name for f in shoot.glob("*.mp4")) == ["IMG_1-0.5-1.5.mp4"]
    assert [s["piece"] for s in clips.listing("armada")] == ["IMG_1-0.5-1.5.mp4"]


def test_changing_a_segment_cuts_silver_again_and_drops_the_old_piece(shoot):
    clips.slice("armada")
    clips.segment("261201", "0", "0.8", "1.6", "keep")
    clips.segment("261201", "1", "2", "3", "keep")
    assert sorted(f.name for f in shoot.glob("*.mp4")) == ["IMG_1-0.8-1.6.mp4", "IMG_1-2-3.mp4"]
    with pytest.raises(SystemExit):
        clips.segment("261201", "0", "1.6", "0.8", "keep")  # an end before its start is refused


def test_every_step_is_recorded_in_the_shared_history(shoot):
    jobs.run("slice", clips.slice, "armada")
    with pytest.raises(SystemExit):
        jobs.run("drop", layers.drop, "armada", "nothing.mp4")
    done, failed = jobs.recent()[::-1]
    assert (done["job"], done["status"], failed["status"]) == ("slice", "done", "failed")
    assert jobs.log().parent == shoot.parent.parent / "jobs", "in the store: every account that syncs it sees it"


def saved(shoot):
    return json.loads((shoot.parent / "annotations/261201.json").read_text())["segments"]


def test_a_save_finds_the_segment_the_user_saw_even_after_claude_added_one_before_it(shoot, capsys):
    seen = clips.seen(saved(shoot)[1])
    rows = saved(shoot)
    rows.insert(0, {**rows[0], "start": 3, "end": 3.5})  # Claude annotated another take meanwhile
    (shoot.parent / "annotations/261201.json").write_text(json.dumps({"shoot": "261201", "segments": rows}))
    clips.segment("261201", "1", "2.1", "3", "keep", seen)
    assert [(s["start"], s["verdict"]) for s in saved(shoot)] == [(3, "keep"), (0.5, "keep"), (2.1, "keep")]
    with pytest.raises(SystemExit, match="changed elsewhere since you opened it"):
        clips.segment("261201", "1", "1", "2", "keep", seen)  # that segment is 2.1-3 now: nothing is saved
    assert saved(shoot)[1]["start"] == 0.5


def test_saving_what_is_saved_changes_nothing_and_says_so(shoot, capsys):
    clips.segment("261201", "0", "0.5", "1.5", "keep")
    before = (shoot.parent / "annotations/261201.json").stat().st_mtime_ns
    clips.segment("261201", "0", "0.5", "1.5", "keep")
    assert (shoot.parent / "annotations/261201.json").stat().st_mtime_ns == before
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert (
        last
        == "already saved, nothing changed: IMG_1.MOV 0.5–1.5 s kept, in silver as IMG_1-0.5-1.5.mp4: edits may use it"
    )


def test_a_segment_past_the_end_of_its_clip_is_refused(shoot):
    with pytest.raises(SystemExit, match="IMG_1.MOV is 4.0 s long, so a segment can't end at 6 s"):
        clips.segment("261201", "0", "0.5", "6", "keep")
    assert saved(shoot)[0]["end"] == 1.5


def test_a_cut_that_fails_leaves_the_annotation_and_silver_as_they_were(shoot, monkeypatch):
    clips.slice("armada")
    (shoot.parent.parent / "bronze/armada/IMG_1.MOV").write_bytes(b"not a video")
    monkeypatch.setattr(clips, "length", lambda src: 4.0)
    with pytest.raises(SystemExit, match="ffmpeg couldn't cut IMG_1.MOV 0.8–1.6 s"):
        clips.segment("261201", "0", "0.8", "1.6", "keep")
    assert saved(shoot)[0]["start"] == 0.5
    assert sorted(f.name for f in shoot.iterdir()) == ["IMG_1-0.5-1.5.mp4", "segments.json"]


def test_tagging_labels_a_segment_and_grows_the_shared_tag_list(shoot, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(annotations, "TAGS", tmp_path / "tags.json")
    annotations.TAGS.write_text('[{"tag": "clean", "meaning": "lands clean"}]')
    clips.tag("261201", "1", "fail", "Clean, Falls over!, clean")
    assert (saved(shoot)[1]["label"], saved(shoot)[1]["tags"]) == ("fail", ["clean", "falls-over"])
    assert [t["tag"] for t in annotations.tag_list()] == ["clean", "falls-over"]
    assert capsys.readouterr().out.strip().endswith("(new in the tag list: falls-over)")
    clips.tag("261201", "1", "fail", "clean,falls-over")
    assert capsys.readouterr().out.startswith("already saved, nothing changed")
    with pytest.raises(SystemExit, match="a label is one of"):
        clips.tag("261201", "1", "dance", "")
    clips.tag("261201", "1", "fail", "")
    assert "tags" not in saved(shoot)[1]
