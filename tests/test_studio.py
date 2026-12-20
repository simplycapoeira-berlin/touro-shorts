"""The studio serves only footage and renders, takes uploads safely, and only from its own page."""

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from touro_shorts import review, studio


@pytest.mark.parametrize(
    "rel, ok",
    [
        ("bronze/inbox/IMG_1.MOV", True),
        ("bronze/armada/IMG_1.MOV", True),
        ("silver/armada/IMG_1-0.5-1.5.mp4", True),
        ("gold/armada/a-v1.mp4", True),
        ("gold/armada/cover.jpg", True),
        ("gold/armada/edits/261202-armada.json", False),  # edits are read through Claude, not served
        ("silver/annotations/261201.json", False),
        ("archive/a/gold/x.mp4", False),
        ("bronze/../pyproject.toml", False),
        ("gold/../../secret/x.mp4", False),
        ("/etc/passwd", False),
    ],
)
def test_only_footage_and_renders_are_shown(rel, ok):
    assert studio.shown(rel) == ok


def test_claude_stream_becomes_chat_events():
    say = {"type": "assistant", "message": {"content": [{"type": "text", "text": "two armada takes"}]}}
    ls = {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}
    run = {"type": "assistant", "message": {"content": [ls]}}
    end = {"type": "result", "result": "ok", "session_id": "s1"}
    assert [e for line in (say, run, end) for e in studio.events(json.dumps(line))] == [
        {"text": "two armada takes"},
        {"tool": "Bash ls"},
        {"done": "ok", "session": "s1"},
    ]


def test_a_lost_login_says_how_to_sign_in():
    failed = "Failed to authenticate: OAuth session expired and could not be refreshed"
    said = {"type": "assistant", "message": {"content": [{"type": "text", "text": failed}]}}
    assert studio.events(json.dumps(said)) == [{"text": failed}, {"text": studio.LOG_IN, "login": True}]
    fine = {"type": "assistant", "message": {"content": [{"type": "text", "text": "the take is not logged in yet"}]}}
    assert studio.events(json.dumps(fine)) == [{"text": "the take is not logged in yet"}]


def put(url, name, body, headers):
    request = urllib.request.Request(f"{url}/upload/{name}", data=body, method="PUT", headers=headers)
    try:
        return urllib.request.urlopen(request).status
    except urllib.error.HTTPError as error:
        return error.code


def test_studio_lists_serves_and_uploads(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))  # the store is the temp folder
    Path("gold/armada").mkdir(parents=True)
    Path("gold/armada/a-v1.mp4").write_bytes(b"0123456789")
    server = ThreadingHTTPServer(("127.0.0.1", 0), studio.handler())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    page = {"Content-Type": "application/json"}
    try:
        assert put(url, "IMG_1.MOV", b"clip", page) == 200
        assert put(url, "IMG_1.MOV", b"other", page) == 409  # never overwritten
        assert put(url, "notes.txt", b"x", page) == 400
        assert put(url, "IMG_2.MOV", b"x", {"Content-Type": "text/plain"}) == 403  # a form on another site
        assert put(url, "IMG_2.MOV", b"x", {**page, "Origin": "https://evil.example"}) == 403
        assert Path("bronze/inbox/IMG_1.MOV").read_bytes() == b"clip" and not Path("bronze/inbox/IMG_2.MOV").exists()
        state = json.load(urllib.request.urlopen(url + "/state"))
        assert state["inbox"] == ["bronze/inbox/IMG_1.MOV"] and state["projects"][0]["out"] == ["gold/armada/a-v1.mp4"]
        assert state["projects"][0]["stage"] == "edited" and state["drive"] == str(tmp_path.resolve())
        assert json.load(urllib.request.urlopen(url + "/stamp")) == {"stamp": studio.store.stamp()}
        render = url + "/file/gold%2Farmada%2Fa-v1.mp4"
        ranged = urllib.request.Request(render, headers={"Range": "bytes=2-4"})
        assert urllib.request.urlopen(ranged).read() == b"234"
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(url + "/file/pyproject.toml")
        assert b"studio.js" in urllib.request.urlopen(url).read()
        for module in (
            "studio.js",
            "local.js",
            "desktop.js",
            "views.js",
            "chat.js",
            "dom.js",
            "share.js",
            "places.js",
            "trim.js",
            "base.css",
        ):
            assert urllib.request.urlopen(f"{url}/{module}").status == 200
        with pytest.raises(urllib.error.HTTPError):  # only page files, by bare name
            urllib.request.urlopen(url + "/..%2Fstudio.py")
    finally:
        server.shutdown()


def test_without_a_store_the_page_asks_for_one(monkeypatch, tmp_path):
    monkeypatch.delenv("TOURO_DATA", raising=False)
    monkeypatch.delenv("TOURO_STORE", raising=False)
    monkeypatch.setattr(studio.store, "LOCAL", tmp_path / "store.local")
    assert studio.state()["drive"] == "" and studio.state()["projects"] == []


def post(url, path, body):
    request = urllib.request.Request(url + path, data=json.dumps(body).encode(), method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def test_the_page_shares_and_removes_versions_and_logs_each_step(tmp_path, monkeypatch):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path / "store"))
    gold = tmp_path / "store/gold/armada"
    gold.mkdir(parents=True)
    (gold / "a-v1.mp4").write_bytes(b"render")
    server = ThreadingHTTPServer(("127.0.0.1", 0), studio.handler())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        assert post(url, "/step", {"name": "share", "args": ["armada", "../bronze/x.mp4"]})[0] == 404
        assert post(url, "/step", {"name": "rm", "args": ["armada"]})[0] == 404, "only the app's own steps run"
        assert post(url, "/step", {"name": "slice", "args": ["nothing"]})[0] == 404, "only real projects"
        assert post(url, "/step", {"name": "share", "args": ["armada", "a-v1.mp4"]})[0] == 200
        assert studio.state()["jobs"][0]["job"] == "share", "every step is in the platform's history"
        assert post(url, "/step", {"name": "drop", "args": ["armada", "a-v1.mp4"]})[0] == 200
        assert studio.state()["projects"][0]["gold"] == [] and not (gold / "a-v1.mp4").exists()
        status, why = post(url, "/step", {"name": "slice", "args": ["armada"]})
        assert status == 409 and "no kept segments" in why, "a stopped step says why instead of failing silently"
        assert post(url, "/step", {"name": "store", "args": ["a", "b"]})[0] == 404
    finally:
        server.shutdown()


def test_the_review_page_never_saves_over_a_newer_annotation_file(monkeypatch, tmp_path):
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    path = tmp_path / "silver/annotations/261201.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"shoot": "261201", "segments": [{"src": "bronze/a/IMG_1.MOV", "start": 0, "end": 1}]}))
    server = ThreadingHTTPServer(("127.0.0.1", 0), review.handler(Path("silver/annotations/261201.json"), {}))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        seen = json.load(urllib.request.urlopen(url + "/data"))
        seen["annotations"]["segments"][0]["verdict"] = "keep"
        code, said = post(url, "/data", seen)
        assert code == 200
        seen["version"] = json.loads(said)["version"]  # its own saves follow one another
        assert post(url, "/data", seen)[0] == 200
        path.write_text(path.read_text().replace('"end": 1', '"end": 0.8'))  # the app saved it meanwhile
        assert post(url, "/data", seen)[0] == 409
        assert '"end": 0.8' in path.read_text()
    finally:
        server.shutdown()
