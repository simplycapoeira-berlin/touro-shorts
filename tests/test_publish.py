"""Sharing through the GitHub queue: nothing posts by accident, twice, at the wrong time, or from
a stranger. GitHub and Instagram are faked, so these tests never touch the network."""

import json
from datetime import UTC, datetime

import pytest

from touro_shorts import models, publish

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)


def test_time_needs_a_zone_and_the_future():
    assert publish.when("2026-12-02T18:00+01:00", NOW) == "2026-12-02T17:00+00:00"
    with pytest.raises(ValueError, match="time zone"):
        publish.when("2026-12-02T18:00", NOW)
    with pytest.raises(ValueError, match="past"):
        publish.when("2026-11-01T18:00+01:00", NOW)


def test_the_plan_survives_the_issue_body():
    plan = {"at": "2026-12-02T17:00+00:00", "channels": ["instagram"], "caption": "Martelo de chão", "release": "r"}
    assert publish.read_plan(publish.plan_body(plan)) == plan


class FakeGitHub:
    """Answers `gh` calls; records them so tests can check what would have happened."""

    def __init__(self, issues=()):
        self.calls, self.issues = [], list(issues)

    def __call__(self, *args):
        self.calls.append(args)
        if args[0] == "api":
            return json.dumps(self.issues)
        return "https://github.com/o/r/issues/1\n" if args[:2] == ("issue", "create") else ""


def issue(number, at, author="OWNER", channels=("instagram",)):
    plan = {"at": at, "channels": list(channels), "caption": "Martelo", "release": "r1", "video": "v.mp4"}
    return {"number": number, "author_association": author, "body": publish.plan_body(plan)}


def test_queue_keeps_the_video_private_and_opens_a_scheduled_issue(monkeypatch, tmp_path):
    gh = FakeGitHub()
    monkeypatch.setattr(publish, "_gh", gh)
    video = tmp_path / "martelo-v3.mp4"
    video.write_bytes(b"mp4")
    url = publish.queue(video, "2026-12-02T17:00+00:00", "Martelo de chão", ["instagram"])
    assert url == "https://github.com/o/r/issues/1"
    release = next(c for c in gh.calls if c[:2] == ("release", "create"))
    assert "--draft" in release and str(video) in release, "the video waits in a private draft release"
    create = next(c for c in gh.calls if c[:2] == ("issue", "create"))
    plan = publish.read_plan(create[create.index("--body") + 1])
    assert plan["release"] == release[2] and plan["video"] == video.name and "scheduled" in create


def test_publish_posts_only_due_trusted_plans_and_never_retries(monkeypatch):
    gh = FakeGitHub(
        [
            issue(1, "2026-11-28T11:45+00:00"),  # due
            issue(2, "2026-11-28T13:00+00:00"),  # not yet
            issue(3, "2026-11-28T11:00+00:00", author="NONE"),  # a stranger's issue on the public repo
            issue(4, "2026-11-28T11:30+00:00", channels=("instagram", "mastodon")),  # one channel fails
        ]
    )
    posted = []
    monkeypatch.setattr(publish, "_gh", gh)
    monkeypatch.setitem(publish.PLATFORMS, "instagram", lambda video, caption: posted.append(caption) or "ig9")

    assert publish.publish_due(NOW) == ["1", "4"]
    assert posted == ["Martelo", "Martelo"]
    edits = {c[2]: c for c in gh.calls if c[:2] == ("issue", "edit")}
    assert "posted" in edits["1"] and "failed" in edits["4"], "a partly failed post is never retried"
    assert all("--remove-label" in e and "scheduled" in e for e in edits.values())
    assert ("issue", "close", "1") in gh.calls and ("issue", "close", "4") not in gh.calls


def test_instagram_uploads_the_file_then_publishes(monkeypatch, tmp_path):
    monkeypatch.setenv("IG_USER_ID", "17841")
    monkeypatch.setenv("IG_ACCESS_TOKEN", "secret")
    calls = []
    answers = iter([{"id": "c1"}, {"success": True}, {"status_code": "IN_PROGRESS"}, {"status_code": "FINISHED"}])

    def fake_http(method, url, fields=None, data=None, headers=None):
        calls.append((method, url, fields, headers))
        return {"id": "m1"} if url.endswith("media_publish") else next(answers)

    monkeypatch.setattr(publish, "_http", fake_http)
    monkeypatch.setattr(publish.time, "sleep", lambda _: None)
    video = tmp_path / "v.mp4"
    video.write_bytes(b"0123")

    assert publish.instagram(video, "Martelo de chão") == "m1"
    assert calls[0][2]["media_type"] == "REELS" and calls[0][2]["caption"] == "Martelo de chão"
    assert calls[1][1].startswith(publish.RUPLOAD) and calls[1][3]["file_size"] == "4", "the file itself, no link"
    assert calls[-1][2]["creation_id"] == "c1"
    assert all("secret" not in url for _, url, _, _ in calls), "the token never goes into a URL"


def test_caption_lives_in_the_edit_and_is_checked():
    edit = {"type": "sequence", "clips": [{"src": "in/a.mov"}], "output": "out/a.mp4", "cards": []}
    assert models.problems({**edit, "post": {"caption": "Martelo de chão #capoeira"}}) == []
    assert any("1..2200" in m for m in models.problems({**edit, "post": {"caption": ""}}))
    assert any("only a" in m for m in models.problems({**edit, "post": {"caption": "x", "at": "monday"}}))
    assert any("only a" in m for m in models.problems({**edit, "post": "just text"}))
