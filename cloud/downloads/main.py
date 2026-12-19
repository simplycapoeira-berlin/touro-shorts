"""Shared downloads: a small Cloud Run function in front of the private gold bucket (src/touro_shorts/layers.py).

Friends open /p/<project>?key=… and see every file in gs://$BUCKET/<project>/, with a preview of
each video. Download goes through /d/<object>?key=…, which redirects to a V4 signed URL that
expires after LINK_MINUTES, so the bucket itself never becomes public. One shared ACCESS_KEY
lets in whoever has it (it is kept in the Shorts manager artifact, which only invited people can
open). Rotating the key locks everyone out until the artifact gets the new one.
"""

import hmac
import html
import os
import re
from datetime import timedelta
from urllib.parse import quote

LINK_MINUTES = 15  # long enough to start a big download on a phone, short enough to be useless if forwarded
VIDEO = re.compile(r"\.(mp4|mov|m4v|webm)$", re.I)
SAFE = re.compile(r"^[\w.\- /]+$")  # object names we sign: no "..", no control characters, no URL tricks


def allowed(key, expected):
    return bool(expected) and hmac.compare_digest(key.encode(), expected.encode())


def safe_path(path):
    return bool(path) and SAFE.match(path) is not None and ".." not in path and not path.startswith("/")


def size(n):
    return f"{n / 1e6:.0f} MB" if n >= 1e6 else f"{max(n, 1) / 1e3:.0f} kB"


def card(name, href, n, preview, key):
    e = html.escape  # quotes too, so values are safe inside attributes
    video = f'<video src="{e(preview)}" preload="metadata" controls playsinline></video>' if preview else ""
    button = f'<a class="btn" href="{e(href)}?key={quote(key)}">Download</a>'
    return f"<article>{video}<h2>{e(name)}</h2><p>{size(n)}</p>{button}</article>"


def page(title, rows, key):
    """The download page. rows: (name, url_path, bytes, preview_url or None); everything is escaped."""
    cards = "".join(card(*row, key) for row in rows)
    empty = "<p class=empty>Nothing uploaded here yet.</p>" if not rows else ""
    return f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>{html.escape(title)} · downloads</title>
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;800;900&display=swap">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#111);--ink:light-dark(#111,#f4f3ef);--y:#f7e018}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Archivo,system-ui,sans-serif}}
header{{background:var(--y);color:#111;padding:28px 20px}}
h1{{font-weight:900;font-size:clamp(36px,8vw,64px);line-height:.95;text-transform:lowercase;margin:0;letter-spacing:-.03em}}
header p{{margin:8px 0 0}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:20px;padding:20px;max-width:1240px;margin:auto}}
article{{display:flex;flex-direction:column;gap:6px}}
video{{width:100%;aspect-ratio:9/16;background:#111;border:3px solid #111;object-fit:cover}}
h2{{font-size:16px;margin:0;overflow-wrap:anywhere}} article p{{margin:0;font-size:14px;opacity:.7}}
.btn{{display:inline-flex;align-items:center;justify-content:center;height:44px;padding:0 18px;background:var(--y);
color:#111;border:2px solid #111;font-weight:800;text-decoration:none;align-self:flex-start}}
.empty{{grid-column:1/-1;text-align:center;opacity:.7}}
</style></head><body><header><h1>{html.escape(title)}</h1>
<p>Tap Download. On iPhone the video goes to Files › Downloads; share it from there to save it to Photos.</p></header>
<main>{cards}{empty}</main></body></html>"""


def _signed(blob, credentials, inline=False):
    # Cloud Run has no private key file: sign through IAM with the function's own service account.
    disposition = "inline" if inline else f'attachment; filename="{blob.name.rsplit("/", 1)[-1]}"'
    return blob.generate_signed_url(
        version="v4",
        expiration=timedelta(minutes=LINK_MINUTES),
        service_account_email=credentials.service_account_email,
        access_token=credentials.token,
        response_disposition=disposition,
    )


def _storage():
    import google.auth
    import google.auth.transport.requests
    from google.cloud import storage

    credentials, project = google.auth.default()
    credentials.refresh(google.auth.transport.requests.Request())
    return storage.Client(project=project, credentials=credentials).bucket(os.environ["BUCKET"]), credentials


def downloads(request):
    """HTTP entry point. Routes: /p/<project> (its files with previews), /d/<object> (signed redirect)."""
    if not allowed(request.args.get("key", ""), os.environ.get("ACCESS_KEY", "")):
        return "This link needs the access key from the Shorts manager.", 403
    kind, _, rest = request.path.strip("/").partition("/")
    if kind not in ("p", "d") or not safe_path(rest):
        return "Open a project from the Shorts manager.", 404
    bucket, credentials = _storage()
    if kind == "d":
        blob = bucket.blob(rest)
        if not blob.exists():
            return "Not found.", 404
        return "", 302, {"Location": _signed(blob, credentials), "Cache-Control": "no-store"}
    blobs = sorted((b for b in bucket.list_blobs(prefix=rest + "/") if not b.name.endswith("/")), key=lambda b: b.name)
    preview = {b.name: _signed(b, credentials, inline=True) for b in blobs if VIDEO.search(b.name)}
    rows = [(b.name[len(rest) + 1 :], f"/d/{quote(b.name)}", b.size or 0, preview.get(b.name)) for b in blobs]
    return page(rest, rows, request.args["key"]), 200, {"Cache-Control": "no-store"}
