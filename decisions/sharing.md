# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion, in one shared Google Drive.** Per project: `bronze/` raw clips,
  `silver/` every render, `gold/` what is chosen to share (`layers.py`); only `promote` writes gold.
- **Drive for desktop does the cloud part.** The layers are plain folders on the editing computer
  (`$TOURO_DRIVE`, never committed), synced and shared by Drive; copies are verified archive copies.
- **One app, four stages.** The Shorts manager's link is the app: Ingest fills bronze (also from a
  phone's `bronze/inbox`, `collect`), Work silver, Pick's Promote (`share`) gold, and Share lists
  gold from the app's database with Drive download links. Friends see only Share.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.

## Log

### 2026-12-19: bronze, silver and gold layers (bkavlak)

**Feedback:** "a medallion architecture … This short management will have access to gold layer only."

**Decision:** three layers named after the project; `push` fills bronze and silver, `promote` gold.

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
