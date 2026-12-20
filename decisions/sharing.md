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
- **Gold holds videos and covers**, each marked `kind` (video, thumbnail); Share's Download opens that
  one file. The page lists projects newest first, in sc-capoeira.de's round shapes (pills, 16px cards).

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.
- **Download to the whole gold folder** (Share's fallback): on a phone it opened all of gold in Drive.
- **Asking for paths** the app can find (repo, Drive folder): users didn't know which folder was meant.

## Log

Compacted 2026-12-20 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

### 2026-12-20: Download opens that one video, never the gold folder (bkavlak)

**Feedback:** "when people click that download, it opens exactly that video … it basically opened the whole gold layer"

**Decision:** each Share entry's `drive` is its own file's link (`share` reads the Drive id that Drive for
desktop marks on the file). Without one there is no Download: the old fallback to the gold folder is gone.
