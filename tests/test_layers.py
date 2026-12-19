"""Layers: bronze holds the raw footage as delivered, gold every version; copies are verified archive
copies that never overwrite, and a version leaves gold only when a user removes it."""

import json

import pytest

from touro_shorts import layers


@pytest.fixture
def setup(monkeypatch, tmp_path):
    drive = tmp_path / "Shared drive"
    drive.mkdir()
    monkeypatch.setenv("TOURO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("TOURO_DRIVE", str(drive))
    for folder, name in [("in", "IMG_1.MOV"), ("out", "armada-v1.mp4"), ("out", "armada-v2.mp4")]:
        f = tmp_path / "data/projects/armada" / folder / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(name.encode())
    return drive


def test_push_copies_a_project_folder_into_its_layer(setup, monkeypatch):
    monkeypatch.setattr(layers.timeline, "duration", lambda f: 3.0)
    layers.push("armada", "bronze")
    layers.push("armada", "gold")
    assert (setup / "bronze/armada/IMG_1.MOV").read_bytes() == b"IMG_1.MOV"
    assert json.loads((setup / "bronze/armada/delivery.json").read_text())["clips"]["IMG_1.MOV"]["seconds"] == 3.0
    assert layers.gold("armada") == ["armada-v1.mp4", "armada-v2.mp4"], "gold keeps every version"
    layers.push("armada", "gold")  # a re-run is a no-op


def test_drop_removes_one_version_from_the_project_and_gold(setup, tmp_path):
    layers.push("armada", "gold")
    layers.drop("armada", "armada-v1.mp4")
    assert layers.gold("armada") == ["armada-v2.mp4"]
    assert not (tmp_path / "data/projects/armada/out/armada-v1.mp4").exists()
    assert "armada-v1.mp4" not in json.loads((setup / "gold/armada/manifest.json").read_text())
    with pytest.raises(SystemExit):
        layers.drop("armada", "../in/IMG_1.MOV")


@pytest.mark.parametrize("layer", ["silver", "raw"])
def test_silver_is_cut_never_pushed_and_unknown_layers_are_refused(setup, layer):
    with pytest.raises(SystemExit):
        layers.push("armada", layer)
    assert not (setup / layer).exists()


def test_no_drive_folder_stops_before_copying(setup, monkeypatch):
    monkeypatch.setenv("TOURO_DRIVE", str(setup / "not mounted"))
    with pytest.raises(SystemExit):
        layers.push("armada", "bronze")


def test_the_drive_folder_can_come_from_the_data_folder(setup, monkeypatch, tmp_path):
    monkeypatch.delenv("TOURO_DRIVE")
    (tmp_path / "data/drive.local").write_text(f"{setup}\n")
    layers.share("armada", "armada-v1.mp4")
    assert layers.gold("armada") == ["armada-v1.mp4"], "the app lists gold without manifest.json"


def test_without_a_drive_the_studio_shows_no_gold(setup, monkeypatch):
    monkeypatch.delenv("TOURO_DRIVE")
    assert layers.gold("armada") == []


def test_share_puts_one_render_and_its_newest_cover_in_gold(setup, tmp_path):
    out = tmp_path / "data/projects/armada/out"
    for name in ["armada-cover-v1.jpg", "armada-cover-v2.jpg"]:
        (out / name).write_bytes(name.encode())
    layers.share("armada", "armada-v2.mp4")
    assert layers.gold("armada") == ["armada-cover-v2.jpg", "armada-v2.mp4"]
    layers.share("armada", "armada-cover-v1.jpg")
    assert layers.gold("armada") == ["armada-cover-v1.jpg", "armada-cover-v2.jpg", "armada-v2.mp4"], (
        "an alternative thumbnail alone"
    )
    assert [layers.kind(f) for f in layers.gold("armada")] == ["thumbnail", "thumbnail", "video"]


def test_collect_brings_new_phone_clips_into_the_inbox_and_keeps_them_in_drive(setup, tmp_path):
    phone = setup / "bronze/inbox"
    phone.mkdir(parents=True)
    for name in ["IMG_9.MOV", "IMG_8.mp4", "notes.txt", ".IMG_7.MOV"]:
        (phone / name).write_bytes(name.encode())
    assert [f.name for f in layers.phone()] == ["IMG_8.mp4", "IMG_9.MOV"]
    layers.collect()
    assert sorted(f.name for f in (tmp_path / "data/in").glob("*")) == ["IMG_8.mp4", "IMG_9.MOV"]
    assert layers.phone() == [] and (phone / "IMG_9.MOV").exists(), "collected once, never moved"


def test_without_a_drive_inbox_there_is_nothing_to_collect(setup):
    assert layers.phone() == []


def test_drive_finds_the_shared_folder_by_its_layers(setup, monkeypatch, tmp_path):
    monkeypatch.delenv("TOURO_DRIVE")
    shared = (
        tmp_path / "CloudStorage/GoogleDrive-x/My Drive/projects/sport/club/content/media/video/touro-shorts"
    )  # a real depth
    for layer in ("bronze", "gold", ".hidden"):
        (shared / layer).mkdir(parents=True)
    (tmp_path / "data").mkdir(exist_ok=True)
    monkeypatch.setattr(layers, "PLACES", (str(tmp_path / "CloudStorage"),))
    layers.link()
    assert layers.root() == shared, "found without typing a path, and remembered in drive.local"


def test_drive_starts_the_layers_in_a_picked_empty_folder(setup, monkeypatch, tmp_path):
    monkeypatch.delenv("TOURO_DRIVE")
    (tmp_path / "data").mkdir(exist_ok=True)
    picked = tmp_path / "new shared folder"
    picked.mkdir()
    layers.link(str(picked))
    assert sorted(f.name for f in picked.iterdir()) == ["bronze", "gold", "silver"]
    assert layers.root() == picked


def test_drive_stops_when_it_finds_none_or_several(setup, monkeypatch, tmp_path):
    monkeypatch.setattr(layers, "PLACES", (str(tmp_path / "nowhere"),))
    with pytest.raises(SystemExit):
        layers.link()
    for name in ("a", "b"):
        for layer in ("bronze", "gold"):
            (tmp_path / "two" / name / layer).mkdir(parents=True)
    with pytest.raises(SystemExit, match="pick the shared folder"):
        layers.link(str(tmp_path / "two"))
