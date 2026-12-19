# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion, in one shared Google Drive.** Per project: `bronze/` for raw
  clips, `silver/` for every render and alternative, `gold/` for what is chosen to share
  (`src/touro_shorts/layers.py`). The studio fills bronze and silver; only `promote` writes gold,
  so nothing is shared by accident.
- **Drive for desktop does the cloud part.** The layers are plain folders on the editing computer
  (`$TOURO_DRIVE`, never committed); Drive syncs them, and sharing is Drive's own sharing. No API,
  no login, no servers. Copies are archive copies: verified, never overwritten, never deleted.
- **The Shorts manager links to gold.** Each video carries its gold folder's Drive link; friends
  open it from the artifact and download in Drive, on an iPhone or a computer.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, a signed-link function, Terraform; PR 28's first
  commits): too much to run and pay for, rejected by the owner for Drive.

## Log

### 2026-12-19: share project videos with friends through signed links (bkavlak)

**Feedback:** "users could see different alternative videos for that project … download these videos"

**Decision:** a Cloud Storage bucket behind a signed-link function. Replaced the same day, below.

### 2026-12-19: bronze, silver and gold layers (bkavlak)

**Feedback:** "a medallion architecture … This short management will have access to gold layer
only. In studio, we will deal with bronze and silver."

**Decision:** three layers, folders named after the project; `push` fills bronze and silver from
`in/` and `out/`, `promote` copies chosen renders to gold. The manager reaches gold only.

### 2026-12-19: Google Drive instead of Google Cloud (bkavlak)

**Feedback:** "This got a bit complex. What I want to use Google Drive … my friends will be able
to download these through Artifact … without complicating with Google Cloud systems?"

**Decision:** the layers are folders in a shared Drive, filled through Drive for desktop; the
artifact links each video to its gold folder. Buckets, function and Terraform removed.
The studio shows what is in gold and offers "Share in gold"; its brief and the skill push and promote.
