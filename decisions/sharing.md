# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers in one shared Google Drive** ([store.md](store.md)); Drive for desktop syncs and shares its plain
  folders. The app finds the folder by its `store.json` or layers (`touro-shorts store`), and the repo too.
- **One platform.** The app: Ingest, Clips, Edits, Share, Jobs (`jobs/`, in the Drive, so every account sees it).
  Share is the friends' wall, an artifact of its own (`wall.html`) framed in the tab; the app hands it each version. It watches the store (`store.stamp`) and shows new results by itself,
  as a "New results are in" button while a video plays or a field is typed in.
- **Gold holds videos and covers**, each marked `kind`; Share's Download opens that one file (its own Drive link, or
  none). Each video's poster is a frame of it. Projects are listed newest first, in sc-capoeira.de's round shapes.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.
- **Download to the whole gold folder** (Share's fallback): on a phone it opened all of gold in Drive.
- **Asking for paths** the app can find (repo, Drive folder): users didn't know which folder was meant.
- **A video's poster only from its cover**: videos shared without a cover (or before it) showed a blank card.
- **One artifact for editors and friends**: it needs the computer, so it couldn't be shared by invitation.
- **Reading the store only after a chat or step ends**: renders made meanwhile, or by others, stayed hidden.

## Log

Compacted 2026-12-20 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

### 2026-12-20: The friends' wall is its own artifact (bkavlak)

**Feedback:** sharing the app said "This artifact asks for full access to the computer, so it can't be shared by invitation"; "let's separate but edit app should be able to communicate with that share wall"

**Decision:** `web/wall.html`, published alone (db, assets, no desktop), holds `videos`; the app embeds it and passes each version as input, the wall answers.
