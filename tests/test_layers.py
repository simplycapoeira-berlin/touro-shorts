"""Layers: bronze holds the raw footage as delivered, gold every version and cover, each marked a video
or a thumbnail; a version leaves gold only when a user removes it."""

import json
import subprocess

import pytest
from PIL import Image

from touro_shorts import layers


@pytest.fixture
def setup(monkeypatch, tmp_path):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    for name in [
        "bronze/armada/IMG_1.MOV",
        "gold/armada/armada-v1.mp4",
        "gold/armada/armada-v2.mp4",
        "gold/armada/armada-cover-v1.jpg",
    ]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(name.encode())
    (tmp_path / "gold/armada/edits").mkdir()
    (tmp_path / "gold/armada/edits/261202-armada.json").write_text("{}")
    return tmp_path


def test_gold_lists_results_only_each_a_video_or_a_thumbnail(setup):
    assert layers.gold("armada") == ["armada-cover-v1.jpg", "armada-v1.mp4", "armada-v2.mp4"], "not its edits"
    assert [layers.kind(f) for f in layers.gold("armada")] == ["thumbnail", "video", "video"]
    assert layers.gold("nothing-yet") == []


def test_delivery_records_each_raw_clip_as_delivered(setup, monkeypatch):
    monkeypatch.setattr(layers.timeline, "duration", lambda f: 3.0)
    layers.deliver("armada")
    found = json.loads((setup / "bronze/armada/delivery.json").read_text())
    assert found == {"project": "armada", "clips": {"IMG_1.MOV": {"bytes": 23, "seconds": 3.0}}}


def test_share_checks_the_file_is_in_gold(setup, capsys):
    layers.share("armada", "armada-cover-v1.jpg")
    assert capsys.readouterr().out == "gold: armada + armada-cover-v1.jpg (thumbnail)\n"
    for name in ["armada-v9.mp4", "../bronze/armada/IMG_1.MOV"]:
        with pytest.raises(SystemExit):
            layers.share("armada", name)


def test_share_names_the_drive_file_so_download_opens_that_one(setup, capsys, monkeypatch):
    seen = []
    monkeypatch.setattr(layers, "drive_id", lambda path: seen.append(path.name) or "1qho_ULDl_iwDF0_kcvJQeHtqVF7guzIZ")
    layers.share("armada", "armada-v2.mp4")
    assert seen == ["armada-v2.mp4"]
    assert (
        capsys.readouterr().out.splitlines()[0]
        == "link: https://drive.google.com/file/d/1qho_ULDl_iwDF0_kcvJQeHtqVF7guzIZ/view"
    )


def test_share_makes_a_poster_from_the_video_at_its_move(setup, capsys, monkeypatch):
    render = setup / "gold/armada/armada-hook-v3.mp4"
    video = ["-f", "lavfi", "-i", "testsrc=size=180x320:rate=30", "-t", "2", "-pix_fmt", "yuv420p", str(render)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *video], check=True)
    (setup / "gold/armada/edits/261218-armada-hook.json").write_text(
        json.dumps({"output": "gold/armada/armada-hook.mp4"})
    )
    seen = []
    monkeypatch.setattr(layers.thumbnail, "moment", lambda edit, length: seen.append((edit, length)) or 1.5)
    layers.share("armada", "armada-hook-v3.mp4")
    assert capsys.readouterr().out.splitlines()[0] == "poster: gold/armada/posters/armada-hook-v3.jpg"
    assert seen == [({"output": "gold/armada/armada-hook.mp4"}, 2.0)], "the edit that made this render"
    assert Image.open(setup / "gold/armada/posters/armada-hook-v3.jpg").size == (layers.POSTER_W, 640)
    assert "armada-hook-v3.jpg" not in layers.gold("armada"), "a poster is no result of its own"


def test_a_video_ffmpeg_cant_read_is_still_shared_without_a_poster(setup, capsys):
    layers.share("armada", "armada-v2.mp4")
    assert capsys.readouterr().out == "gold: armada + armada-v2.mp4 (video)\n"


def test_drive_id_is_none_without_drive_for_desktop(setup, monkeypatch):
    monkeypatch.setattr(layers.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError()))
    assert layers.drive_id(setup / "gold/armada/armada-v1.mp4") is None
    answer = type("Run", (), {"returncode": 0, "stdout": "local-123\n"})
    monkeypatch.setattr(layers.subprocess, "run", lambda *a, **k: answer)
    assert layers.drive_id(setup / "gold/armada/armada-v1.mp4") is None, "not uploaded yet"


def test_drop_removes_one_version_from_gold(setup):
    (setup / "gold/armada/manifest.json").write_text(json.dumps({"armada-v1.mp4": "x", "armada-v2.mp4": "y"}))
    layers.drop("armada", "armada-v1.mp4")
    assert layers.gold("armada") == ["armada-cover-v1.jpg", "armada-v2.mp4"]
    assert json.loads((setup / "gold/armada/manifest.json").read_text()) == {"armada-v2.mp4": "y"}
    for name in ["armada-v1.mp4", "../bronze/armada/IMG_1.MOV"]:
        with pytest.raises(SystemExit):
            layers.drop("armada", name)
