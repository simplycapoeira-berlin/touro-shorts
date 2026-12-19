# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion, in one shared Google Drive.** Per project: `bronze/` raw footage
  as delivered, `silver/` its kept segments cut (`clips.py`), `gold/` every version (`layers.py`).
- **Drive for desktop does the cloud part.** The layers are plain folders on the editing computer
  (`$TOURO_DRIVE`, never committed), synced and shared by Drive; copies are verified archive copies.
- **One platform.** The Shorts manager's link is the app: Ingest, Clips, Edits, Share and Jobs. The
  history (`jobs.jsonl`) is in the Drive, so every account sees it; friends see only Share.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.

## Log

### 2026-12-19: Google Drive instead of Google Cloud (bkavlak)

**Feedback:** "This got a bit complex. What I want to use Google Drive … without complicating with Google Cloud"

**Decision:** the layers are folders in a shared Drive, filled through Drive for desktop; the
artifact links each video to its gold folder. Buckets, function and Terraform removed.

### 2026-12-19: one product, the Shorts manager as home (bkavlak)

**Feedback:** "this short manager is going to be our data management … push them into gold"

**Decision:** studio and manager merge into one app with four stages (PRODUCT.md), migrated one pull
request at a time. The owner chose one app for editors and friends, friends limited to gold.

### 2026-12-19: the first iteration of the one app (bkavlak)

**Feedback:** "Let's go till the end … let's finalize one iteration. We may need to reiterate."

**Decision:** the studio gets the four stage tabs and the manager's look; Promote adds to the Share list.

### 2026-12-19: silver is cut segments, gold every version, jobs are history (bkavlak)

**Feedback:** "civil layer is going to be clipped, annotated pieces … gold layer … different versions"

**Decision:** renders move from silver to gold; silver is re-cut from bronze when a segment changes.
This redefines the first medallion ("short management will have access to gold layer only").
