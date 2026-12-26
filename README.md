<p align="center"><img src="docs/readme/banner.jpg" alt="Touro Shorts: raw footage in, every short shared" width="100%"></p>

<p align="center">
  <b>The capoeira shorts studio of <a href="https://sc-capoeira.de/">Simplesmente Capoeira</a>.</b><br>
  Drop in a shoot, tell Claude in your project what to make, get brand-perfect shorts, and share them with the whole group.
</p>

<p align="center"><img src="https://img.shields.io/badge/format-1080×1920%20·%2012–20s-111111?style=for-the-badge" alt="format"> <img src="https://img.shields.io/badge/layers-bronze%20·%20silver%20·%20gold-F7E018?style=for-the-badge&labelColor=111111" alt="layers"> <img src="https://img.shields.io/badge/edits%20with-Claude-F7E018?style=for-the-badge&labelColor=111111" alt="Claude"> <img src="https://img.shields.io/badge/python-3.13%20·%20uv-F7E018?style=for-the-badge&labelColor=111111" alt="python"></p>

<p align="center"><a href="https://www.youtube.com/@Tourocapoeira">TOURO on YouTube</a> · <a href="https://sc-capoeira.de/">sc-capoeira.de</a> ·
  <a href="PRODUCT.md">Product</a> · <a href="STYLE.md">Style spec</a> · <a href="AGENTS.md">Contributing</a></p>

---

## Text that moves like capoeira

Words land on the peak of a movement, the yellow marker sweeps in on the hit, and a kick can knock
the letters off screen. Every cover is a real frame at the move's sharpest moment. The same inputs
always give the same video.

<p align="center"><img src="docs/readme/covers.jpg" alt="Covers of eight shorts: martelo, armada, aú trançado, cadeira, diagonal, ginga, chão, talent" width="100%"></p>

## One platform, three layers

Everything lives in one shared Google Drive, so every editor with Drive for desktop sees the same
footage, the same versions and the same history. The app finds that folder by itself.

<p align="center"><img src="docs/readme/layers.jpg" alt="Bronze raw footage, silver clips, gold edits" width="100%"></p>

**1 · Ingest (bronze).** Drop clips on the page or into the Drive inbox from your phone. **Projectify** copies a request to paste to Claude in your own Claude project: it looks at every clip, groups them into one project per move, and asks before it moves anything.
<img src="docs/readme/ingest.jpg" alt="Ingest tab" width="100%">

**2 · Clips (silver).** Every kept segment, cut and playable. Change its start and end to the second, keep or reject it, and silver is cut again. **Pick a cover frame** makes the cover from the exact frame you choose. The panel on the left finds, filters and sorts the projects by state, sharing and date.
<img src="docs/readme/clips.jpg" alt="Clips tab in dark mode" width="100%">

**3 · Edits (gold).** Ask Claude, in your Claude project, for a video in plain words. Each render is a new version, never overwritten: compare them, share the good one, remove the rest. The app has no chat of its own; its buttons copy ready-made requests for Claude.
<img src="docs/readme/edits.jpg" alt="Edits tab: the project panel, every version, and requests to copy for Claude" width="100%">

**4 · Share.** A wall of finished shorts and their alternative thumbnails, each marked video or thumbnail. Friends see only this, read-only, as one card per project: it opens a pop-up with a Download for each video and thumbnail. Mark a video published once it's live.
<img src="docs/readme/share.jpg" alt="Share wall" width="100%">

**5 · Jobs.** Every step, by whom, how long, and how it ended, kept in the shared Drive. In light and dark, with the website's pills and soft corners.
<img src="docs/readme/jobs.jpg" alt="Jobs history" width="100%">

## Quick start

Needs [uv](https://docs.astral.sh/uv/) and `ffmpeg` (`brew install uv ffmpeg`).

```bash
uv sync
uv run touro-shorts store           # find the shared store in Drive (or `store <folder>` to start one)
uv run touro-shorts studio          # open the app: Ingest, Clips, Edits, Share, Jobs
```

The same app installs as a Mac app from its claude.ai link: it finds this folder and the Drive by itself.

## Under the hood

Every button runs a command, and every command is logged as a job. Paths are inside the store.

```bash
uv run touro-shorts annotate <yymmdd> bronze/inbox/<clip>.MOV ...  # candidate segments; Claude labels them
uv run touro-shorts review silver/annotations/<yymmdd>.json   # keep, reject, trim and tag clips in the browser
uv run touro-shorts sort silver/annotations/<yymmdd>.json     # tagged clips move into bronze/<p>/
uv run touro-shorts slice <p>                                 # cut the kept segments into silver
uv run touro-shorts render gold/<p>/edits/<yymmdd>-<name>.json # a new version: gold/<p>/<name>-v<n>.mp4
uv run touro-shorts thumbnail gold/<p>/edits/<yymmdd>-<name>.json [t] [clip]  # the Instagram cover, a real frame
```

`peaks`, `sheet`, `covers`, `segment`, `pictures`, `share`, `drop`, `check`, `jobs`, `migrate`, `clean` and `archive` are listed by `uv run touro-shorts`.

## The edit file

An edit is one video as data, checked before anything renders (every broken rule listed at once):

```json
{
  "type": "sequence",
  "clips": [
    {"src": "bronze/261120-talent-practice/IMG_7011.MOV", "start": 11.6, "end": 12.7, "speed": 0.5, "hook": true},
    {"src": "bronze/261120-talent-practice/IMG_7011.MOV", "start": 1.0, "end": 16.6}
  ],
  "output": "gold/261120-talent-practice/261120-sequence.mp4",
  "brightness": -0.05,
  "cards": [
    {"text": "It is not about talent", "in": 0.9, "hit": 1.55, "shrink": 3.0, "beats": [9.0], "out": 9.6, "kick": "left"},
    {"text": "It is about practice", "in": 10.2, "hit": 10.85, "out": 16.1, "kick": "left"}
  ]
}
```

- **`type`:** `sequence` or `educational` (recipes in [STYLE.md §8](STYLE.md)), written into the output's metadata.
- **`clips`:** played in order with hard cuts. `start`/`end` are seconds in the source; `speed` is
  0.5–2. A multi-clip video opens with the clips marked `"hook": true`. `intro` [start, end] plays a
  second cut first; `text` names a step or a hook's card; `kick`/`kick_at` knock that card away.
  Footage facts are checked: `count`, `move`, `hand`, `landing`; `"fun": true` marks the closing fun tag.
  Paths are inside the data folder or use variables (`$SC_CONTENT/...`), never personal paths.
- **`cards`:** the last word is the key word, set huge with the yellow marker; times are on the final
  timeline. `in` starts it, `hit` lands it, `out` sends it off; `kick` (`left`/`right`) knocks the
  letters away, `shrink` snaps it into its corner, `beats` make it pop. Educational edits generate theirs.
- **`brightness`** (−0.2..0.2): grades the footage only, never the text.
- **`annotations`:** the shoot's `annotations/<yymmdd>.json`; then every cut must lie in a kept segment.

Only on request: `clean` keeps one version; `archive <name> <layer|all> [project|yymmdd-yymmdd] [plan] [remove]`
copies layers into `archive/<name>/`, sha256-checked.

## License

[CC BY 4.0](LICENSE): use, change and share it, also commercially, with credit to
touro-shorts by simplycapoeira-berlin. Exceptions: the Archivo fonts in
[src/touro_shorts/fonts/](src/touro_shorts/fonts/) keep the
[SIL Open Font License 1.1](src/touro_shorts/fonts/OFL.txt); the TOURO (`docs/touro-logo.jpg`) and
Simplesmente Capoeira (`src/touro_shorts/web/logo.png`) logos and the footage in `docs/readme/`
belong to their owners.
