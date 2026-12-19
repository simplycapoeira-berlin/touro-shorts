# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion, in one shared Google Drive.** Per project: `bronze/` raw clips,
  `silver/` every render, `gold/` what is chosen to share (`layers.py`); only `promote` writes gold.
- **Drive for desktop does the cloud part.** The layers are plain folders on the editing computer
  (`$TOURO_DRIVE`, never committed), synced and shared by Drive: no API, login or servers. Copies are
  archive copies: verified, never overwritten, never deleted.
- **One app, four stages.** The Shorts manager is home: Ingest fills bronze, Work silver, Pick
  (Promote) gold, and Share lists gold with each video's Drive link, so friends download it on a
  phone. Friends see only Share; bronze and silver need the editing computer.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, a signed-link function, Terraform; PR 28's first
  commits): too much to run and pay for, rejected by the owner for Drive.

## Log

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

### 2026-12-19: one product, the Shorts manager as home (bkavlak)

**Feedback:** "this short manager is going to be our data management … push them into gold"

**Decision:** studio and manager merge into one app with four stages (PRODUCT.md), migrated one pull
request at a time. The owner chose one app for editors and friends, friends limited to gold.
