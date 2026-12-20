# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers in one shared Google Drive** ([store.md](store.md)); Drive for desktop syncs and shares its plain
  folders. The app finds the folder by its `store.json` or layers (`touro-shorts store`), and the repo too.
- **One platform.** The Shorts manager's link is the app: Ingest, Clips, Edits, Share, Jobs (`jobs.jsonl`, in the Drive,
  so every account sees it); friends see Share. It watches the store (`store.stamp`) and shows new results by itself.
- **Gold holds videos and covers**, each marked `kind`; Share's Download opens that one file. Projects are listed newest first, in sc-capoeira.de's round shapes (pills, 16px cards).

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.
- **Download to the whole gold folder** (Share's fallback): on a phone it opened all of gold in Drive.
- **Asking for paths** the app can find (repo, Drive folder): users didn't know which folder was meant.
- **Reading the store only after a chat or step ends**: renders made meanwhile, or by others, stayed hidden.

## Log

Compacted 2026-12-20 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

### 2026-12-20: Download opens that one video, never the gold folder (bkavlak)

**Feedback:** "when people click that download, it opens exactly that video … it basically opened the whole gold layer"

**Decision:** each Share entry's `drive` is its own file's link (`share` reads the Drive id that Drive for
desktop marks on the file). Without one there is no Download: the old fallback to the gold folder is gone.

### 2026-12-20: New results show by themselves (bkavlak)

**Feedback:** "the results are not really visible … ensure that when we having new data, the app is able to detect and show it"

**Decision:** the page asks for the store's stamp (`/stamp`; the installed app runs `touro-shorts watch`) and reads the store again when it changes. A video playing, a field typed in or a Remove waiting turns the redraw into a "New results are in" button. A render Claude names before making it waits in the chat and plays once it is in gold, instead of a red "can't open".
