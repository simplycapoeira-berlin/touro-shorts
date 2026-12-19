# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers, like a medallion, in one shared Google Drive.** Per project: `bronze/` raw footage
  as delivered, `silver/` its kept segments cut (`clips.py`), `gold/` every version (`layers.py`).
- **Drive for desktop does the cloud part.** The layers are plain folders on the editing computer
  (`$TOURO_DRIVE`, never committed), synced and shared by Drive; copies are verified archive copies.
  The app finds that folder by its `store.json` or layers (`touro-shorts store`), and the repo too.
- **One platform.** The Shorts manager's link is the app: Ingest, Clips, Edits, Share and Jobs. The
  history (`jobs.jsonl`) is in the Drive, so every account sees it; friends see only Share.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.
- **Asking for paths** the app can find (repo, Drive folder): users didn't know which folder was meant.

## Log

### 2026-12-19: silver is cut segments, gold every version, jobs are history (bkavlak)

**Feedback:** "civil layer is going to be clipped, annotated pieces … gold layer … different versions"

**Decision:** renders move from silver to gold; silver is re-cut from bronze when a segment changes.

### 2026-12-19: find the folders, and the website's round shapes (bkavlak)

**Feedback:** "I didn't get which folder we should provide … I see a lot of rectangle … much smoother"

**Decision:** the app finds the repo and layers folder itself, asking only if it can't. Its look follows
sc-capoeira.de: pills for buttons and tabs, 16px cards, 18px media, a white top bar, soft lifts.

### 2026-12-19: the newest shoot first, and the real move names (bkavlak)

**Feedback:** "order the projects on the left panel in descending order according to the date"

**Decision:** the page sorts projects by date prefix, newest first; unnamed-2/3 are armada-pulada, pisao-rodado.

### 2026-12-19: gold holds videos and thumbnails, each says which (bkavlak)

**Feedback:** "push alternative thumbnails to gold layer and let people download thumbnail"

**Decision:** a cover can go to gold alone (`share <p> <cover>`) and to Share as its own `kind: thumbnail`.
