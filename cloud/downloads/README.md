# Cloud layers and shared downloads

Every project lives in three private buckets, like a medallion
([src/touro_shorts/layers.py](../../src/touro_shorts/layers.py) has the details):

| Layer | Bucket | Holds | Who uses it |
|---|---|---|---|
| bronze | `<prefix>-bronze/<project>/` | the raw clips (`in/`) | the studio |
| silver | `<prefix>-silver/<project>/` | every render and alternative (`out/`) | the studio |
| gold | `<prefix>-gold/<project>/` | the videos chosen to share | the Shorts manager and friends |

Friends open a project from the Shorts manager artifact and get a page with every gold video of
it, a preview of each and a Download button. Each download is a signed link that works for 15
minutes; no bucket is ever public. Why: [decisions/sharing.md](../../decisions/sharing.md).

## Set up once

The buckets, the function and their rights are Terraform: [infra/README.md](../../infra/README.md).

## Move a project through the layers

Folder names in every bucket are the project's folder name in `data/projects/`, which is also the
artifact's "Repo project" field.

```bash
uv run touro-shorts push <project> bronze                 # raw clips up, once the shoot is sorted
uv run touro-shorts push <project> silver                 # renders and alternatives up, after each round
uv run touro-shorts promote <project> <name>-v3.mp4 ...   # the versions worth sharing, silver to gold
uv run touro-shorts pull <project> bronze                 # edit on another computer
```

Nothing deletes: syncing only adds or updates, and promoting never replaces a gold file.
