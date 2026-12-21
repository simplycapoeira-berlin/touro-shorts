"""The friends' wall sync plan (.claude/skills/sync-wall/plan.py): what to copy, write and delete."""

import importlib.util
import json
from pathlib import Path

PLAN = Path(__file__).parents[1] / ".claude/skills/sync-wall/plan.py"
spec = importlib.util.spec_from_file_location("plan", PLAN)
assert spec and spec.loader
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)


def listing(tmp_path, name, docs):
    file = tmp_path / name
    lines = [f"[note] {json.dumps({'id': k, 'data': d, 'version': v})}" for k, (d, v) in docs.items()]
    file.write_text("\n".join(["notice line", *lines]))
    return plan.documents(file)


def test_a_new_share_copies_its_poster_and_writes_it(tmp_path):
    app = listing(tmp_path, "app", {"a": ({"title": "a", "thumb": "p1"}, 1)})
    wall = listing(tmp_path, "wall", {})
    out = plan.plan(app, wall)
    assert out["copy"] == ["p1"]
    assert out["write"] == [{"op": "set", "path": "videos/a", "data": {"title": "a", "thumb": "p1", "from": "p1"}}]


def test_an_unchanged_share_needs_nothing_and_keeps_the_walls_poster(tmp_path):
    app = listing(tmp_path, "app", {"a": ({"title": "a", "thumb": "p1"}, 3)})
    wall = listing(tmp_path, "wall", {"a": ({"title": "a", "thumb": "w1", "from": "p1"}, 2)})
    assert plan.plan(app, wall) == {"copy": [], "write": [], "delete": []}


def test_an_edit_is_written_over_the_walls_version_and_an_unshare_deleted(tmp_path):
    app = listing(tmp_path, "app", {"a": ({"title": "a", "status": "published", "thumb": "p1"}, 4)})
    wall = listing(
        tmp_path, "wall", {"a": ({"title": "a", "status": "ready", "thumb": "w1", "from": "p1"}, 2), "b": ({}, 7)}
    )
    out = plan.plan(app, wall)
    assert out["copy"] == []
    assert out["write"][0]["ifVersion"] == 2 and out["write"][0]["data"]["thumb"] == "w1"
    assert out["delete"] == [{"op": "delete", "path": "videos/b", "ifVersion": 7}]
