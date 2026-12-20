# Sharing decisions

Why footage and finished videos are stored and reach friends the way they do.

## Why it works this way

- **Three layers in one shared Google Drive** ([store.md](store.md)); Drive for desktop syncs and shares its plain
  folders. The app finds the folder by its `store.json` or layers (`touro-shorts store`), and the repo too.
- **One platform.** The Shorts manager's link is the app: Ingest, Clips, Edits, Share, Jobs (`jobs/`, in the Drive,
  so every account sees it); friends see Share. It watches the store (`store.stamp`) and shows new results by itself,
  as a "New results are in" button while a video plays or a field is typed in.
- **Gold holds videos and covers**, each marked `kind`; Share's Download opens that one file (its own Drive link, or
  none). Each video's poster is a frame of it. Projects are listed newest first, in sc-capoeira.de's round shapes.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.
- **Download to the whole gold folder** (Share's fallback): on a phone it opened all of gold in Drive.
- **Asking for paths** the app can find (repo, Drive folder): users didn't know which folder was meant.
- **A video's poster only from its cover**: videos shared without a cover (or before it) showed a blank card.
- **Reading the store only after a chat or step ends**: renders made meanwhile, or by others, stayed hidden.

## Log

Compacted 2026-12-20 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

### 2026-12-20: Every shared video's poster is a frame of the video (bkavlak)

**Feedback:** "we are not showing anything … let's just show something from the video which represent the video so that users could understand what this video is about"

**Decision:** `share` writes `gold/<p>/posters/<render>.jpg` (360 px): the hook move at its peak, or the first
frame after it with no card (`thumbnail.moment`); the app uploads it as the poster of every new version.
