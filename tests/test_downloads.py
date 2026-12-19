"""The shared-downloads function (cloud/downloads/main.py): only the key opens it, only safe object
names are signed, and file names from the bucket can never become markup."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location("downloads", Path(__file__).parents[1] / "cloud/downloads/main.py")
assert spec and spec.loader
dl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dl)


class Blob:
    def __init__(self, name, size=2_500_000):
        self.name, self.size = name, size

    def exists(self):
        return self.name == "armada/armada-v2.mp4"

    def generate_signed_url(self, **kw):
        return f"https://signed/{self.name}?d={kw['response_disposition']}&min={kw['expiration'].seconds // 60}"


class Bucket:
    def blob(self, name):
        return Blob(name)

    def list_blobs(self, prefix):
        names = ["armada/armada-v2.mp4", "armada/<b>cover</b>.jpg", "armada/", "queixada/q-v1.mp4"]
        return [Blob(n) for n in names if n.startswith(prefix)]


@pytest.fixture
def call(monkeypatch):
    monkeypatch.setenv("ACCESS_KEY", "s3cret")
    creds = SimpleNamespace(service_account_email="sa@x", token="t")
    monkeypatch.setattr(dl, "_storage", lambda: (Bucket(), creds))
    return lambda path, key="s3cret": dl.downloads(SimpleNamespace(path=path, args={"key": key}))


@pytest.mark.parametrize("key", ["", "wrong", "s3cre"])
def test_wrong_key_is_refused(call, key):
    assert call("/p/armada", key)[1] == 403


def test_no_key_configured_lets_nobody_in(call, monkeypatch):
    monkeypatch.setenv("ACCESS_KEY", "")
    assert call("/p/armada", "")[1] == 403


@pytest.mark.parametrize("path", ["/d/../secrets", "/d/a/%2e%2e", "/p/", "/x/armada", "/d//etc/passwd"])
def test_unsafe_paths_are_not_signed(call, path):
    assert call(path)[1] == 404


def test_project_page_lists_only_its_files_escaped(call):
    body, status, _ = call("/p/armada")
    assert status == 200
    assert "armada-v2.mp4" in body and "q-v1.mp4" not in body
    assert "<b>cover</b>" not in body and "&lt;b&gt;cover&lt;/b&gt;" in body
    assert body.count("<video") == 1, "only videos get a preview"
    assert 'href="/d/armada/armada-v2.mp4?key=s3cret"' in body


def test_download_redirects_to_a_short_lived_attachment_link(call):
    _, status, headers = call("/d/armada/armada-v2.mp4")
    assert status == 302
    assert headers["Location"].startswith("https://signed/armada/armada-v2.mp4")
    assert 'attachment; filename="armada-v2.mp4"' in headers["Location"]
    assert f"min={dl.LINK_MINUTES}" in headers["Location"]


def test_missing_file_is_not_found(call):
    assert call("/d/armada/gone.mp4")[1] == 404
