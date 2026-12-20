"""Every example edit in the test store must pass the rules and be safe to publish. The users' own
edits live in their store, where `touro-shorts check` runs the same rules."""

import json
import shutil
from pathlib import Path

import pytest

from touro_shorts import models, studio

STORE = Path(__file__).parent / "store"
EDITS = sorted((STORE / "gold").glob("*/edits/*.json"))


@pytest.fixture(autouse=True)
def example_store(monkeypatch):
    monkeypatch.setenv("TOURO_DATA", str(STORE))  # edits name their annotations by store path


@pytest.mark.parametrize("path", EDITS, ids=[p.name for p in EDITS])
def test_edit_follows_the_rules(path):
    assert models.problems(json.loads(path.read_text())) == []


@pytest.mark.parametrize("path", EDITS, ids=[p.name for p in EDITS])
def test_edit_has_no_machine_specific_paths(path):
    # Edits are public: absolute or home paths leak a collaborator's folders (and e.g. their email).
    edit = json.loads(path.read_text())
    paths = [c["src"] for c in edit["clips"]] + [edit["output"]]
    assert not [p for p in paths if p.startswith(("/", "~"))], (
        "use bronze/<project>/..., bronze/inbox/... or $SC_CONTENT/..."
    )


@pytest.mark.parametrize("path", EDITS, ids=[p.name for p in EDITS])
def test_edit_name_and_output(path):
    edit = json.loads(path.read_text())
    assert path.stem[:6].isdigit(), "edit files are named <yymmdd>-<name>.json"
    project = path.parents[1].name  # one folder per shared video, in each layer
    assert edit["output"] == f"gold/{project}/{path.stem}.mp4", "renders go to gold/<project>/"


def test_every_edit_belongs_to_a_project():
    assert not list((STORE / "gold").glob("*/*.json")), "edits live in gold/<project>/edits/"


def test_check_runs_the_rules_on_every_edit_in_the_store(capsys):
    models.check()
    assert capsys.readouterr().out.strip() == f"{len(EDITS)} edit(s) follow the rules"


def test_the_manifest_that_migrate_and_archive_write_is_no_edit_or_shoot(capsys, tmp_path, monkeypatch):
    shutil.copytree(STORE, tmp_path / "store")
    edits = tmp_path / "store" / EDITS[0].parent.relative_to(STORE)
    for folder in (edits, tmp_path / "store/silver/annotations"):
        (folder / "manifest.json").write_text('{"x.json": "abc"}')
    monkeypatch.setenv("TOURO_DATA", str(tmp_path / "store"))
    models.check()
    assert capsys.readouterr().out.strip() == f"{len(EDITS)} edit(s) follow the rules"
    state = studio.state()
    assert "manifest" not in state["shoots"]
    assert not any("manifest.json" in p["edits"] for p in state["projects"])
