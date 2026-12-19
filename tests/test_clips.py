"""Silver: kept segments become cut pieces with segments.json; changing a segment in the app cuts
silver again, and the platform's history records every step."""

import json
import subprocess

import pytest

from touro_shorts import clips, jobs, layers


@pytest.fixture
def shoot(monkeypatch, tmp_path):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("TOURO_DRIVE", str(tmp_path / "drive"))
    (tmp_path / "drive").mkdir()
    raw = tmp_path / "data/projects/armada/in/IMG_1.MOV"
    raw.parent.mkdir(parents=True)
    make = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=180x320:rate=10", "-t", "4", str(raw)]
    subprocess.run(make, check=True)
    seg = {"src": "projects/armada/in/IMG_1.MOV", "label": "move", "project": "armada"}
    segments = [
        {**seg, "start": 0.5, "end": 1.5, "verdict": "keep"},
        {**seg, "start": 2, "end": 3, "verdict": "reject"},
    ]
    (tmp_path / "data/annotations").mkdir()
    (tmp_path / "data/annotations/261201.json").write_text(json.dumps({"shoot": "261201", "segments": segments}))
    return tmp_path / "drive/silver/armada"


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
    assert jobs.log() == shoot.parent.parent / "jobs.jsonl", "every account that syncs the Drive sees it"
