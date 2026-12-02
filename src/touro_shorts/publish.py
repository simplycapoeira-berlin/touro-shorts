"""Sharing: finished shorts are queued on GitHub and published by a scheduled GitHub Actions
workflow (.github/workflows/publish.yml), so no laptop or server has to be on.

- `queue` (`touro-shorts schedule ... --yes`, on a user's machine) puts the render into a private
  draft release and opens an issue labelled "scheduled", with the plan as JSON in its body.
- `publish_due` (`touro-shorts publish`, the workflow every 15 minutes) posts every due plan, then
  closes its issue as "posted", or marks it "failed". It never retries, so nothing posts twice.

A new platform is one function in PLATFORMS: (video path, caption) -> the post's id. Its keys come
from the environment (GitHub Actions secrets), never from the repo.
"""

import json
import os
import re
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

TRUSTED = {"OWNER", "MEMBER", "COLLABORATOR"}  # the repo is public: only its people can queue posts
GRAPH = "https://graph.facebook.com/v23.0"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload/v23.0"


def when(text, now=None):
    """The publish time in UTC. It must name its time zone, so a post never goes out an hour off,
    and it must be in the future."""
    at = datetime.fromisoformat(text)
    if at.tzinfo is None:
        raise ValueError(f"give the time zone too, e.g. {text}+01:00 (Berlin winter time)")
    if at <= (now or datetime.now(UTC)):
        raise ValueError(f"{text} is in the past")
    return at.astimezone(UTC).isoformat(timespec="minutes")


def plan_body(plan):
    return (
        "Queued by `touro-shorts schedule`. The workflow `publish` posts it at the time below.\n"
        "To cancel, close this issue. To change it, close it and schedule again.\n\n"
        f"```json\n{json.dumps(plan, indent=2, ensure_ascii=False)}\n```\n"
    )


def read_plan(body):
    return json.loads(re.search(r"```json\n(.*?)```", body, re.S).group(1))


def queue(video, at, caption, channels):
    """Upload the video to a private draft release and open the issue the workflow will post."""
    release = f"post-{video.stem}-{datetime.now(UTC):%Y%m%d%H%M%S}"
    _gh(
        "release",
        "create",
        release,
        str(video),
        "--draft",
        "--title",
        release,
        "--notes",
        "Video for a scheduled post.",
    )
    plan = {"at": at, "channels": channels, "caption": caption, "release": release, "video": video.name}
    for label in ("scheduled", "posted", "failed"):
        _gh("label", "create", label, "--force")
    title = f"Post {video.name} on {', '.join(channels)} at {at}"
    return _gh("issue", "create", "--title", title, "--label", "scheduled", "--body", plan_body(plan)).strip()


def publish_due(now=None):
    """Post every scheduled plan whose time has come. Returns the issue numbers it handled."""
    repo = os.environ.get("GITHUB_REPOSITORY", "{owner}/{repo}")
    issues = json.loads(_gh("api", f"repos/{repo}/issues?labels=scheduled&state=open&per_page=100"))
    handled = []
    for issue in issues:
        number, plan = str(issue["number"]), read_plan(issue["body"])
        if issue["author_association"] not in TRUSTED or datetime.fromisoformat(plan["at"]) > (
            now or datetime.now(UTC)
        ):
            continue
        results = _post(plan)
        ok = all(not r.startswith("failed") for r in results.values())
        report = "\n".join(f"- {channel}: {result}" for channel, result in results.items())
        _gh("issue", "comment", number, "--body", f"Published at {datetime.now(UTC):%Y-%m-%d %H:%M} UTC:\n{report}")
        _gh("issue", "edit", number, "--remove-label", "scheduled", "--add-label", "posted" if ok else "failed")
        if ok:
            _gh("issue", "close", number)
        handled.append(number)
    return handled


def _post(plan):
    """Post one plan on each of its channels; a failing channel never stops the others."""
    with tempfile.TemporaryDirectory() as folder:
        _gh("release", "download", plan["release"], "--pattern", plan["video"], "--dir", folder)
        video, results = Path(folder) / plan["video"], {}
        for channel in plan["channels"]:
            try:
                results[channel] = f"posted, id {PLATFORMS[channel](video, plan['caption'])}"
            except Exception as error:  # report it on the issue; the other channels still go out
                results[channel] = f"failed: {error}"
        return results


def instagram(video, caption):
    """Publish a Reel by uploading the file to Instagram directly (no public link needed).
    Needs IG_USER_ID and IG_ACCESS_TOKEN (a Meta system-user token, which doesn't expire)."""
    user, token = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    fields = {"media_type": "REELS", "upload_type": "resumable", "caption": caption, "access_token": token}
    container = _http("POST", f"{GRAPH}/{user}/media", fields)["id"]
    data = video.read_bytes()
    headers = {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))}
    _http("POST", f"{RUPLOAD}/{container}", data=data, headers=headers)
    for _ in range(60):  # Instagram processes the video before it can be published
        status = _http("GET", f"{GRAPH}/{container}?fields=status_code", headers={"Authorization": f"OAuth {token}"})
        status = status["status_code"]
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError("Instagram could not process the video")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram was still processing the video after 10 minutes")
    return _http("POST", f"{GRAPH}/{user}/media_publish", {"creation_id": container, "access_token": token})["id"]


PLATFORMS = {"instagram": instagram}


def _gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def _http(method, url, fields=None, data=None, headers=None):
    if fields is not None:
        data = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(url, data, headers or {}, method=method)
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)
