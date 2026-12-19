<p align="center">
  <a href="https://www.youtube.com/@Tourocapoeira"><img src="docs/touro-logo.jpg" alt="TOURO capoeira logo" width="200"></a>
</p>

<h1 align="center">touro-shorts</h1>

<p align="center">
  <b>Text that moves like capoeira.</b><br>
  Words land on the peak of a movement, and a kick can knock them off screen.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/format-1080×1920%20·%2012–20s-111111?style=flat-square" alt="format">
  <img src="https://img.shields.io/badge/python-3.13-F7E018?style=flat-square&labelColor=111111" alt="python 3.13">
  <img src="https://img.shields.io/badge/uv-managed-F7E018?style=flat-square&labelColor=111111" alt="uv">
  <img src="https://img.shields.io/badge/font-Archivo-F7E018?style=flat-square&labelColor=111111" alt="Archivo">
</p>

<p align="center">
  <a href="https://www.youtube.com/@Tourocapoeira">TOURO on YouTube</a> ·
  <a href="https://sc-capoeira.de/">Simplesmente Capoeira</a> ·
  <a href="STYLE.md">Style spec</a>
</p>

---

An AI editing assistant for capoeira video editors. Bring raw clips and a few words, talk to
Claude, and get brand-consistent [Simplesmente Capoeira](https://sc-capoeira.de/) shorts
(12–20 s, 1080×1920). The same inputs always give the same video.

- [PRODUCT.md](PRODUCT.md): what the product is and why.
- [STYLE.md](STYLE.md): the visual rules and the two video types (`sequence`, `educational`).
- [decisions/](decisions/): why each rule exists. [AGENTS.md](AGENTS.md): how to change this repo.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and `ffmpeg` (`brew install uv ffmpeg`).

```bash
uv sync && mkdir -p data/in   # all footage, edits and renders live in data/ ($TOURO_DATA moves it); paths below are inside it
```

## Make a short

```bash
uv run touro-shorts annotate <yymmdd> in/<clip>.MOV ...  # candidates per clip; Claude labels them
uv run touro-shorts sheet in/<clip>.MOV                 # every second on one page: spot moves and fun moments
uv run touro-shorts review annotations/<yymmdd>.json      # in your browser: keep, reject, trim, tag projects
uv run touro-shorts studio                                 # the app: Ingest, Work, Pick and Share (chat with Claude)
uv run touro-shorts sort annotations/<yymmdd>.json        # tagged clips move into projects/<p>/in/
uv run touro-shorts peaks in/<clip>.MOV                 # when the strongest moves happen
cp projects/261120-talent-practice/261120-sequence.json projects/<p>/<yymmdd>-<name>.json  # one folder per video
uv run touro-shorts render projects/<p>/<yymmdd>-<name>.json   # a new version each time: out/<name>-v<n>.mp4
uv run touro-shorts thumbnail projects/<p>/<yymmdd>-<name>.json [t]  # Instagram cover, a real frame (t: own pick)
```

## The edit file

An edit is one video as data, checked before anything renders (every broken rule listed at once):

```json
{
  "type": "sequence",
  "clips": [
    {"src": "in/IMG_7011.MOV", "start": 11.6, "end": 12.7, "speed": 0.5, "hook": true},
    {"src": "in/IMG_7011.MOV", "start": 1.0, "end": 16.6}
  ],
  "output": "out/261120-sequence.mp4",
  "brightness": -0.05,
  "cards": [
    {"text": "It is not about talent", "in": 0.9, "hit": 1.55, "shrink": 3.0, "beats": [9.0], "out": 9.6, "kick": "left"},
    {"text": "It is about practice", "in": 10.2, "hit": 10.85, "out": 16.1, "kick": "left"}
  ]
}
```

- **`type`:** `sequence` or `educational` (recipes in [STYLE.md §8](STYLE.md)). It is written
  into the output's metadata.
- **`clips`:** played in order with hard cuts.
  - `start`/`end` are seconds in the source; `speed` is 0.5–2 (0.5 = slow motion).
  - A multi-clip video opens with a hook: the leading clips marked `"hook": true`.
  - `intro` [start, end] plays a second cut of the same source first (an educational step's
    finger count). `text` names a step, or on a hook its card; `kick`/`kick_at` (s into the
    clip) let an educational hook or `outro` move knock that card away.
  - Footage facts, all checked: `count`, `move`, `hand`, `landing`; `"fun": true` marks the closing fun tag ([§8](STYLE.md)).
  - Paths are inside the data folder (`projects/<p>/in/...`) or use variables (`$SC_CONTENT/...`), never personal paths.
- **`cards`:** the last word is the key word, set huge with the yellow marker. Times are on the
  final timeline.
  - `in`: the card starts appearing. `hit`: the key word has landed. `out`: it starts leaving.
  - `kick` (`left`/`right`): at `out`, a kick knocks the letters away.
  - `shrink`: the card snaps small into its corner and stays until `out`.
  - `beats`: kicks or big moves; each one makes the card pop.
  - Educational edits leave out `cards`: the step cards are generated.
- **`brightness`** (−0.2..0.2): grades the footage only, never the text.
- **`annotations`:** the shoot's `annotations/<yymmdd>.json`; then every cut must lie in a segment you kept.

## Finish

Only when you are done, and only on request:

```bash
uv run touro-shorts clean projects/<p>/<file>.json [n]               # keep version n (default: latest), delete the others
uv run touro-shorts archive projects/<p>/<file>.json "<Drive folder>"  # copy inputs, render and edit to cold storage
```

`archive` writes `<folder>/<edit name>/`, checks every copy with sha256 (`manifest.json`) and never
overwrites or deletes; the folder must already exist, so a mistyped path fails. `data/in/` is yours to clear.

## License

[CC BY 4.0](LICENSE): use, change and share it, also commercially, with credit to
touro-shorts by simplycapoeira-berlin. Three exceptions: the Archivo fonts in
[src/touro_shorts/fonts/](src/touro_shorts/fonts/) keep the
[SIL Open Font License 1.1](src/touro_shorts/fonts/OFL.txt), and the TOURO (`docs/touro-logo.jpg`)
and Simplesmente Capoeira (`src/touro_shorts/web/logo.png`) logos belong to their owners.
