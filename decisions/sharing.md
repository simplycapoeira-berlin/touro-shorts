# Sharing decisions

## Why it works this way

- **Three layers in one shared Google Drive** ([store.md](store.md)); Drive for desktop syncs and shares its plain
  folders. The app finds the folder by its `store.json` or layers (`touro-shorts store`), and the repo too.
- **One platform.** The app: Ingest, Clips, Edits, Share (its list: share, publish, unshare), Jobs (`jobs/`, in the
  Drive). The friends' wall (`wall.html`, its own artifact) is a copy, synced hourly (`sync-wall` skill).
- **Gold holds videos and covers**, each marked `kind`; a video's Download opens its own Drive link (or none), a cover
  saves as itself by claude.ai's `downloads` (iPhone: Save Image). Edits tags what is shared. Each video's poster is a frame of it. Each edit is its own entry; Share and the wall group a project's entries in one card with its thumbnail (the entry marked `front` first, a video's frame while there is none), whose pop-up holds the downloads and, for editors, Mark published, Edit and Unshare. Projects are listed newest first, in sc-capoeira.de's round shapes.

## Mistakes not to repeat

- **Google Cloud for a few friends** (buckets, signed links, Terraform; PR 28): too much to run and pay for.
- **Download to the whole gold folder** (Share's fallback): on a phone it opened all of gold in Drive.
- **Asking for paths** the app can find (repo, Drive folder): users didn't know which folder was meant.
- **A video's poster only from its cover**: videos shared without a cover (or before it) showed a blank card.
- **One artifact for editors and friends** (needs the computer: no invitations), or an embed between two (nothing arrived).
- **A Download link to an upload** (`/_blob/`, `download`): claude.ai's frame refuses it; covers failed on an iPhone.
- **One Share entry per project and type**: a second edit took over the first one's title and published status.
- **Reading the store only after a chat or step ends**: renders made meanwhile, or by others, stayed hidden.

## Log

Compacted 2026-12-30 (`git log -- decisions/` has the originals); new ones below ([README.md](README.md)).

### 2026-12-30: The Share tab is the same wall (bkavlak)

**Feedback:** "make share tab on the main app to be same UI with friends wall"; "get in to the projects and click published".

**Decision:** One wall for both. An editor's pop-up adds Mark published, Edit and Unshare to each entry, since each is still published alone; a project counts as published once all its videos are.
