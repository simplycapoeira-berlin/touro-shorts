# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion.** Every project sits in three private buckets: bronze for raw
  clips, silver for every render and alternative, gold for the videos chosen to share
  (`src/touro_shorts/layers.py`). The studio works with bronze and silver; only `promote` writes
  gold, so nothing reaches friends by accident.
- **The Shorts manager sees gold only.** Its download function (`cloud/downloads/main.py`) runs as
  a service account that may read gold and nothing else, and hands out V4 signed links that expire
  after 15 minutes. A forwarded link soon stops working; no bucket is ever public.
- **One shared access key, kept in the artifact.** Whoever the owner invites to the artifact can
  download; rotating the key (re-running `cloud/downloads/deploy.sh`) shuts everyone else out.
- **Links, not fetches.** Artifact pages may not call other hosts, so the manager only links to the
  download page, which opens in the phone's or computer's own browser and downloads natively.
- **Nothing deletes.** Syncs only add or update, and promoting never replaces a gold file.

## Mistakes not to repeat

- None recorded yet.

## Log

### 2026-12-19: share project videos with friends through signed links (bkavlak)

**Feedback:** "for each project there is a connection to Google Cloud, where users could see
different alternative videos for that project. They can send signed URL requests to download these
videos … either iPhone or computer."

**Decision:** a Cloud Run function in front of a private bucket, one page per project and a
15-minute signed redirect per download, behind one access key stored in the artifact. Rejected:
pre-signed links written into the artifact (they expire within 7 days and need Claude to refresh
them) and a public bucket (anyone could guess names).

### 2026-12-19: bronze, silver and gold layers (bkavlak)

**Feedback:** "a medallion architecture … bronze layer for my raw footages … silver layer for
interim artifacts … gold layer, which will be different videos that could be shared … This short
management will have access to gold layer only. In studio, we will deal with bronze and silver."

**Decision:** three buckets per setup (`<prefix>-bronze|silver|gold`), folders named after the
project; `push`/`pull` sync a project's `in/` and `out/` with bronze and silver, `promote` copies
chosen renders to gold. The download function reads gold only.
