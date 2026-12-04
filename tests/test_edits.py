"""Every committed edit must pass the rules and must be safe to publish."""

import json
from pathlib import Path

import pytest

from touro_shorts import models

PROJECTS = Path(__file__).parents[1] / "data/projects"
EDITS = sorted(PROJECTS.glob("*/*.json"))


@pytest.mark.parametrize("path", EDITS, ids=[p.name for p in EDITS])
def test_edit_follows_the_rules(path):
    assert models.problems(json.loads(path.read_text())) == []


@pytest.mark.parametrize("path", EDITS, ids=[p.name for p in EDITS])
def test_edit_has_no_machine_specific_paths(path):
    # Edits are public: absolute or home paths leak a collaborator's folders (and e.g. their email).
    edit = json.loads(path.read_text())
    paths = [c["src"] for c in edit["clips"]] + [edit["output"]]
    assert not [p for p in paths if p.startswith(("/", "~"))], (
        "use projects/<project>/in/..., in/... or $SC_CONTENT/..."
    )


@pytest.mark.parametrize("path", EDITS, ids=[p.name for p in EDITS])
def test_edit_name_and_output(path):
    edit = json.loads(path.read_text())
    assert path.stem[:6].isdigit(), "edit files are named <yymmdd>-<name>.json"
    project = path.parent.name  # one folder per shared video: its edits, clips (in/) and renders (out/)
    assert edit["output"] == f"projects/{project}/out/{path.stem}.mp4", "renders go to projects/<project>/out/"


def test_every_edit_belongs_to_a_project():
    assert not list(PROJECTS.glob("*.json")), "edits live in projects/<project>/"
