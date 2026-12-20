"""The store: one shared folder in medallion layers that the app is pointed at. An older data folder
moves in by copies that are verified, with the store's paths, and nothing is deleted on the way."""

import json

import pytest

from touro_shorts import data, store

EDIT = {"clips": [{"src": "projects/261215-armada/in/IMG_1.MOV"}], "output": "projects/261215-armada/out/armada-v1.mp4"}


@pytest.fixture
def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "LOCAL", tmp_path / "store.local")
    monkeypatch.delenv("TOURO_STORE", raising=False)
    monkeypatch.delenv("TOURO_DATA", raising=False)
    monkeypatch.setattr(store, "OLD", tmp_path / "data")
    files = {
        "in/IMG_9.MOV": "new",
        "annotations/261215.json": json.dumps([{"src": "in/IMG_9.MOV"}, {"src": EDIT["clips"][0]["src"]}]),
        "projects/261215-armada/in/IMG_1.MOV": "raw",
        "projects/261215-armada/out/armada-v1.mp4": "render",
        "projects/261215-armada/261217-armada.json": json.dumps(EDIT),
    }
    for name, text in files.items():
        (tmp_path / "data" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "data" / name).write_text(text)
    (tmp_path / "shared").mkdir()
    return tmp_path


def test_a_folder_becomes_the_store_and_is_remembered(setup):
    assert store.root() is None
    store.init(str(setup / "shared"))
    assert store.root() == setup / "shared", "found again through store.local"
    assert {f.name for f in (setup / "shared").iterdir()} == {"bronze", "silver", "gold", "archive", "store.json"}
    with pytest.raises(SystemExit):
        store.init(str(setup / "nowhere"))


def test_the_store_is_found_where_drive_keeps_it(setup, monkeypatch):
    deep = setup / "CloudStorage/GoogleDrive-x/My Drive/projects/sport/club/content/media/video/touro-shorts"
    for layer in ("bronze", "gold"):
        (deep / layer).mkdir(parents=True)
    monkeypatch.setattr(store, "PLACES", (str(setup / "CloudStorage"),))
    store.init()
    assert store.root() == deep, "an older layered Drive folder becomes the store"
    for name in ("a", "b"):
        (setup / "two" / name / "store.json").parent.mkdir(parents=True)
        (setup / "two" / name / "store.json").write_text("{}")
    with pytest.raises(SystemExit, match="pick the shared folder"):
        store.init(str(setup / "two"))


def test_without_a_store_a_command_says_how_to_get_one(setup):
    with pytest.raises(SystemExit, match="touro-shorts store"):
        data.path("gold")


def test_migrate_copies_every_kind_of_data_to_its_layer_with_the_stores_paths(setup):
    store.init(str(setup / "shared"))
    store.migrate(str(setup / "data"))
    shared = setup / "shared"
    assert (shared / "bronze/inbox/IMG_9.MOV").read_text() == "new"
    assert (shared / "bronze/261215-armada/IMG_1.MOV").read_text() == "raw"
    assert (shared / "gold/261215-armada/armada-v1.mp4").read_text() == "render"
    edit = json.loads((shared / "gold/261215-armada/edits/261217-armada.json").read_text())
    assert edit == {"clips": [{"src": "bronze/261215-armada/IMG_1.MOV"}], "output": "gold/261215-armada/armada-v1.mp4"}
    labels = json.loads((shared / "silver/annotations/261215.json").read_text())
    assert [s["src"] for s in labels] == ["bronze/inbox/IMG_9.MOV", "bronze/261215-armada/IMG_1.MOV"]
    assert (setup / "data/projects/261215-armada/in/IMG_1.MOV").exists(), "nothing is deleted"
    assert store.projects() == ["261215-armada"], "inbox and annotations belong to no project"
    store.migrate(str(setup / "data"))  # again: identical copies are skipped


def test_migrate_never_overwrites_a_different_file(setup):
    store.init(str(setup / "shared"))
    (setup / "shared/gold/261215-armada").mkdir(parents=True)
    (setup / "shared/gold/261215-armada/armada-v1.mp4").write_text("another render")
    with pytest.raises(SystemExit, match="not overwriting"):
        store.migrate(str(setup / "data"))


def test_the_stamp_changes_with_what_the_layers_hold(tmp_path, monkeypatch):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    (tmp_path / "gold/261215-armada").mkdir(parents=True)
    before = store.stamp()
    (tmp_path / "silver/previews").mkdir(parents=True)
    (tmp_path / "silver/previews/IMG_1.mp4").write_text("made when a clip is played")
    (tmp_path / "gold/261215-armada/.armada-v2.part.mp4").write_text("still rendering")
    assert store.stamp() == before, "previews and work in progress are not new results"
    (tmp_path / "gold/261215-armada/armada-v2.mp4").write_text("render")
    assert store.stamp() != before, "a new render changes it"
    after = store.stamp()
    (tmp_path / "jobs.jsonl").write_text('{"job": "share"}\n')
    assert store.stamp() != after, "and so does a new line in the history"
