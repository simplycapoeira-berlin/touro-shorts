"""Layers: the studio fills bronze and silver in the shared Drive, only promote writes gold, and
every copy is a verified archive copy that never overwrites or deletes."""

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


def test_push_copies_a_project_folder_into_its_layer(setup):
    layers.push("armada", "bronze")
    layers.push("armada", "silver")
    assert (setup / "bronze/armada/IMG_1.MOV").read_bytes() == b"IMG_1.MOV"
    assert {f.name for f in (setup / "silver/armada").glob("*.mp4")} == {"armada-v1.mp4", "armada-v2.mp4"}
    layers.push("armada", "silver")  # a re-run is a no-op


def test_promote_puts_only_the_chosen_renders_in_gold(setup):
    layers.push("armada", "silver")
    layers.promote("armada", "armada-v2.mp4")
    assert [f.name for f in (setup / "gold/armada").glob("*.mp4")] == ["armada-v2.mp4"]


def test_promote_needs_the_render_in_silver_first(setup):
    with pytest.raises(SystemExit):
        layers.promote("armada", "armada-v2.mp4")
    assert not (setup / "gold").exists()


@pytest.mark.parametrize("layer", ["gold", "raw"])
def test_the_studio_never_pushes_to_gold_or_unknown_layers(setup, layer):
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
    layers.push("armada", "silver")
    layers.promote("armada", "armada-v1.mp4")
    assert layers.gold("armada") == ["armada-v1.mp4"], "the studio lists gold without manifest.json"


def test_without_a_drive_the_studio_shows_no_gold(setup, monkeypatch):
    monkeypatch.delenv("TOURO_DRIVE")
    assert layers.gold("armada") == []


def test_share_pushes_silver_and_promotes_the_render_with_its_newest_cover(setup, tmp_path):
    out = tmp_path / "data/projects/armada/out"
    for name in ["armada-cover-v1.jpg", "armada-cover-v2.jpg"]:
        (out / name).write_bytes(name.encode())
    layers.share("armada", "armada-v2.mp4")
    assert layers.gold("armada") == ["armada-cover-v2.jpg", "armada-v2.mp4"]
    assert (setup / "silver/armada/armada-v1.mp4").exists(), "every alternative stays in silver"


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
