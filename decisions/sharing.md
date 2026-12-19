# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion.** Private buckets per project: bronze for raw clips, silver
  for every render and alternative, gold for what is chosen to share (`src/touro_shorts/layers.py`).
  The studio syncs bronze and silver; only `promote` writes gold, so nothing is shared by accident.
- **The Shorts manager sees gold only.** Its function (`cloud/downloads/main.py`) runs as an
  account that can read gold and nothing else, and hands out V4 links that expire in 15 minutes.
- **One shared access key, kept in the artifact.** Everyone invited to it can download; replacing
  the key in Terraform shuts everyone else out. Artifact pages may not call other hosts, so the
  manager only links to the download page, which opens in the device's own browser.
- **The cloud is code.** Buckets, accounts, rights and the function are Terraform (`infra/`), its
  state in a private bucket of its own. Nothing deletes: syncs add or update, gold is never replaced.

## Mistakes not to repeat

- None recorded yet.

## Log

### 2026-12-19: share project videos with friends through signed links (bkavlak)

**Feedback:** "users could see different alternative videos for that project. They can send
signed URL requests to download these videos … either iPhone or computer."

**Decision:** a function in front of a private bucket, a page per project and a 15-minute signed
redirect per download, behind one key kept in the artifact. Rejected: pre-signed links stored in
the artifact (expire within 7 days, need refreshing) and a public bucket (names can be guessed).

### 2026-12-19: bronze, silver and gold layers (bkavlak)

**Feedback:** "a medallion architecture … This short management will have access to gold layer
only. In studio, we will deal with bronze and silver."

**Decision:** `<prefix>-bronze|silver|gold`, folders named after the project; `push`/`pull` sync
`in/` and `out/`, `promote` copies chosen renders to gold. The download function reads gold only.

### 2026-12-19: manage the buckets with Terraform (bkavlak)

**Feedback:** "Let's do buckets management with Terraform."

**Decision:** `infra/` replaces the setup script; layer buckets get `prevent_destroy`; state sits in `<prefix>-tfstate`.
