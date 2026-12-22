"""A project's picture (pictures.py) comes from the best footage it has, and follows its stage."""

import pytest

from app_world import clip
from touro_shorts import pictures, studio


def project(**given):
    return {"name": "261218-au", "stage": "filmed", "out": [], "segments": [], "clips": [], **given}


def test_the_source_is_the_newest_render_then_a_kept_move_then_the_footage():
    clips = ["bronze/261218-au/a.MOV"]
    rejected = {"src": "r", "start": 0, "end": 1, "verdict": "reject", "label": "move"}
    count = {"src": "c", "start": 0, "end": 1, "verdict": "keep", "label": "count"}
    move = {"src": "m", "start": 2, "end": 4, "verdict": "keep", "label": "move"}
    assert pictures.source(project()) is None
    assert pictures.source(project(clips=clips, segments=[rejected])) == (clips[0], None)
    assert pictures.source(project(clips=clips, segments=[rejected, count, move])) == ("m", 3)
    out = ["gold/261218-au/x-cover-v1.jpg", "gold/261218-au/x-v2.mp4", "gold/261218-au/x-v1.mp4"]
    assert pictures.source(project(clips=clips, segments=[move], out=out)) == (out[1], None)


def test_a_new_stage_gets_a_new_picture_and_drops_the_old(tmp_path, monkeypatch, tmp_path_factory):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    body = clip(tmp_path_factory.getbasetemp())
    (tmp_path / "bronze/261218-au").mkdir(parents=True)
    (tmp_path / "bronze/261218-au/a.MOV").write_bytes(body)
    assert studio.state()["projects"][0]["picture"] == ""
    studio.illustrate()
    assert studio.state()["projects"][0]["picture"] == "silver/previews/261218-au--filmed.jpg"
    (tmp_path / "gold/261218-au").mkdir(parents=True)
    (tmp_path / "gold/261218-au/au-v1.mp4").write_bytes(body)
    assert studio.state()["projects"][0]["picture"] == "", "a render shows the move better than raw footage"
    studio.illustrate()
    assert pictures.listed() == {"261218-au--edited.jpg"}


def test_only_pictures_are_served_from_the_previews():
    assert studio.shown(f"{pictures.FOLDER}/261218-au--filmed.jpg")
    assert not studio.shown(f"{pictures.FOLDER}/IMG_1-22.mp4") and not studio.shown(f"{pictures.FOLDER}/../x.jpg")


def test_a_project_without_footage_says_so():
    with pytest.raises(ValueError, match="no footage"):
        pictures.make(project())
