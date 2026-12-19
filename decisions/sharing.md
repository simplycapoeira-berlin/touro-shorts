# Sharing decisions

Why finished videos reach friends the way they do.

## Why it works this way

- **A private bucket, opened only by signed links.** Renders for friends go to Cloud Storage under
  `<bucket>/<project>/`, the project's name in the repo. A small function
  (`cloud/downloads/main.py`) shows each project's files with previews and hands out V4 signed
  links that expire after 15 minutes, so a forwarded link soon stops working and the bucket is
  never public.
- **One shared access key, kept in the Shorts manager artifact.** Whoever the owner invites to the
  artifact can download; rotating the key (re-running `cloud/downloads/deploy.sh`) shuts everyone
  else out. No accounts to manage for a handful of friends.
- **Links, not fetches.** Artifact pages may not call other hosts, so the manager only links to the
  download page, which opens in the phone's or computer's own browser and downloads natively.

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
