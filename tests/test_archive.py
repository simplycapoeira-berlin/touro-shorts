"""Cold archive: verified copy, idempotent re-run, never overwrites, never deletes."""

import json

import pytest

from touro_shorts import archive


def test_archive_copies_verifies_and_is_idempotent(tmp_path):
    src, dest = tmp_path / "src", tmp_path / "drive" / "edit"
    src.mkdir()
    (src / "clip.mov").write_bytes(b"raw footage")
    first = archive.archive([src / "clip.mov", src / "clip.mov"], dest)
    assert list(first) == ["clip.mov"] and (dest / "clip.mov").read_bytes() == b"raw footage"
    assert json.loads((dest / "manifest.json").read_text()) == first
    assert archive.archive([src / "clip.mov"], dest) == first, "re-archiving must be a no-op"
    assert not list(dest.glob("*.part")), "no partial files left behind"


def test_archive_never_overwrites_and_never_deletes(tmp_path):
    src, dest = tmp_path / "src", tmp_path / "drive"
    src.mkdir()
    (src / "clip.mov").write_bytes(b"raw footage")
    archive.archive([src / "clip.mov"], dest)
    (src / "clip.mov").write_bytes(b"other footage")
    with pytest.raises(SystemExit):
        archive.archive([src / "clip.mov"], dest)
    assert (dest / "clip.mov").read_bytes() == b"raw footage"
    assert (src / "clip.mov").exists()


@pytest.fixture
def layered(monkeypatch, tmp_path):
    """A store with three projects over three shoot dates, in every layer."""
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    for p in ("261201-armada", "261208-au", "261215-pisao-rodado"):
        for name in (f"bronze/{p}/IMG.MOV", f"silver/{p}/piece.mp4", f"gold/{p}/v1.mp4", f"gold/{p}/edits/e.json"):
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text(name)
    return tmp_path


def test_a_layer_is_archived_by_project_or_shoot_date_and_kept_in_place(layered):
    archive.archive_layers("A", "gold", "261201-261208")
    got = {p.relative_to(layered / "archive/A").as_posix() for p in (layered / "archive/A").rglob("*.*")}
    assert {g for g in got if not g.endswith("manifest.json")} == {
        "gold/261201-armada/v1.mp4",
        "gold/261201-armada/edits/e.json",
        "gold/261208-au/v1.mp4",
        "gold/261208-au/edits/e.json",
    }
    assert (layered / "gold/261201-armada/v1.mp4").exists(), "copied, not moved: removing needs `remove`"
    archive.archive_layers("B", "all", "261215-pisao-rodado")
    assert {p.parts[-3] for p in (layered / "archive/B").rglob("*.MOV")} == {"bronze"}
    assert (layered / "archive/B/silver/261215-pisao-rodado/piece.mp4").exists()


def test_plan_copies_nothing_and_remove_frees_the_layer_after_the_copies_check_out(layered, capsys):
    archive.archive_layers("A", "bronze", "261208-au", "plan")
    assert "1 files" in capsys.readouterr().out and not (layered / "archive").exists()
    archive.archive_layers("A", "bronze", "261208-au", "remove")
    assert (layered / "archive/A/bronze/261208-au/IMG.MOV").read_text() == "bronze/261208-au/IMG.MOV"
    assert not (layered / "bronze/261208-au").exists() and (layered / "gold/261208-au/v1.mp4").exists()


@pytest.mark.parametrize(
    "args",
    [("../x", "gold"), ("A", "platinum"), ("A", "gold", "261299-nothing"), ("A", "gold", "270101-270131")],
)
def test_archive_refuses_what_it_cant_name(layered, args):
    with pytest.raises(SystemExit):
        archive.archive_layers(*args)
