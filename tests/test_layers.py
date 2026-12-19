"""Cloud layers: the studio syncs bronze and silver, only promote writes gold, nothing deletes."""

import pytest

from touro_shorts import layers


@pytest.fixture
def calls(monkeypatch, tmp_path):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    monkeypatch.setenv("TOURO_BUCKETS", "sc")
    (tmp_path / "projects/armada/in").mkdir(parents=True)
    seen = []
    monkeypatch.setattr(layers.subprocess, "run", lambda cmd: seen.append(cmd) or type("R", (), {"returncode": 0}))
    return seen, tmp_path


def test_push_mirrors_the_project_folder_into_its_layer(calls):
    seen, root = calls
    layers.push("armada", "bronze")
    assert seen == [
        ["gcloud", "storage", "rsync", "--recursive", str(root / "projects/armada/in"), "gs://sc-bronze/armada"]
    ]


def test_pull_brings_a_layer_back(calls):
    seen, root = calls
    layers.pull("armada", "silver")
    assert seen[0][-2:] == ["gs://sc-silver/armada", str(root / "projects/armada/out")]
    assert (root / "projects/armada/out").is_dir()


def test_promote_copies_silver_to_gold_without_replacing(calls):
    seen, _ = calls
    layers.promote("armada", "armada-steps-a-v7.mp4", "armada-steps-b-v8.mp4")
    assert seen[1] == [
        "gcloud",
        "storage",
        "cp",
        "--no-clobber",
        "gs://sc-silver/armada/armada-steps-b-v8.mp4",
        "gs://sc-gold/armada/armada-steps-b-v8.mp4",
    ]


@pytest.mark.parametrize("layer", ["gold", "raw"])
def test_the_studio_never_syncs_gold_or_unknown_layers(calls, layer):
    with pytest.raises(SystemExit):
        layers.push("armada", layer)
    assert not calls[0]


def test_sync_never_deletes(calls):
    layers.push("armada", "bronze")
    layers.pull("armada", "bronze")
    assert not any(arg.startswith("--delete") for cmd in calls[0] for arg in cmd)


def test_no_bucket_prefix_stops_before_any_upload(calls, monkeypatch):
    monkeypatch.delenv("TOURO_BUCKETS")
    with pytest.raises(SystemExit):
        layers.push("armada", "bronze")
    assert not calls[0]


def test_a_failed_gcloud_stops_the_run(calls, monkeypatch):
    monkeypatch.setattr(layers.subprocess, "run", lambda cmd: type("R", (), {"returncode": 1}))
    with pytest.raises(SystemExit):
        layers.promote("armada", "a.mp4")
