# Product design

**touro-shorts is one app for a capoeira group's shorts, from shoot to share.** Editors bring a shoot,
tell Claude what they want, and get brand-consistent shorts whose text moves with the capoeira. It is
also the group's video library: shoots move through bronze, silver and gold, and friends download gold.

This file says *what* and *why*; [STYLE.md](STYLE.md) the visual rules, [decisions/](decisions/) every choice.

## Who it is for

- **Capoeira groups and schools** (first: Simplesmente Capoeira) that post short movement videos
  and want them to look like their brand, every time.
- **Editors** in those groups: people who know capoeira but not video tools. They tell Claude,
  in their own Claude project, what they want instead of learning an editor; the app itself has no chat.
- **Players on camera** (first: Touro). Their movement is the content. The product's job is to
  frame it, never to cover it.
- **Friends of the group**, who open the shared app on a phone to download the gold videos and
  post them on their own platforms.
- **Developers and contributors** who extend the product through Claude, in parallel, on GitHub.

## What a user does: one platform, a layer per stage

One app for every account: a panel of projects (state, shared or not, dates, counts; search, filter,
sort), and the history of every job. A project moves on only when a user says so; each stage fills one layer of the shared Drive.

1. **Ingest (bronze).** Deliver a shoot: drop the clips on the app, or put them in the Drive inbox
   from a phone. Claude projectifies them into one project per movement; bronze keeps the raw
   footage as delivered, with its metadata (`delivery.json`). The project shows *filmed*.
2. **Clips (silver).** Claude annotates the footage; users see every annotation, keep or reject each
   segment and drag its range on the clip. Only kept segments count for edits; they are cut into silver (*clipped*). Covers' frames are picked here too.
3. **Edits (gold).** Tell Claude what to make, in your own Claude project. Every render is a new version
   in gold (*edited*, then *ready*), never overwritten; users compare and remove versions.
4. **Share.** Users share chosen versions and alternative covers, each marked video or thumbnail, with
   friends to download on a phone; the owner marks them *scheduled* or *published*. **Jobs** lists every step.

**Who sees what.** Accounts with the shared Drive (synced, on a computer that runs the engine) see
and change everything; Share is one card per project, and friends see the same on the wall's own link. Everyone sees the same jobs, since they live in the Drive.

## Core concepts

| Concept | What it is | Where |
|---|---|---|
| **Video type** (model) | The kind of video and its recipe: `sequence` (hook + flowing sequence) or `educational`, which makes three videos from every movement (steps, fail, hook). In output metadata. | `models.py`, STYLE.md §8 |
| **Edit** | One video, described as data: type, clips, text cards, grade. Validated before anything runs. | the store's `gold/*/edits/*.json`, `models.py` |
| **Clip / hook / intro** | Cuts from raw footage. The first clip of a multi-clip video is the hook. An intro is a step's finger count. | `timeline.py` |
| **Card** | A sentence on screen: a small kicker and a huge key word with the yellow marker. | `cards.py` |
| **Beat / kick** | A real movement moment. A beat makes the card pop; a kick knocks the text away. | `cards.py` |
| **Style spec** | The current brand and motion rules, derived from the website and user feedback. | STYLE.md |
| **Decision** | A Log entry per design choice (what was asked, by whom, what was decided) in its area file. | `decisions/` |
| **Project / stage** | One video project per movement, and where it is: filmed, clipped, edited, ready, scheduled, published. | `projects.py` |
| **Layer / job** | A project's Drive folder: bronze (raw), silver (cut segments), gold (versions); a job is one logged step. | `layers.py`, `clips.py`, `jobs.py` |
| **Version / archive** | Every render is a new file, never duplicated; an archive is a verified cold copy. | `versions.py`, `archive.py` |

## Product principles

1. **The movement leads.** Text appears when the body leaves space, reacts to kicks (beats),
   and is knocked away by them. It never blocks the player.
2. **Short attention.** Information arrives fast: readable within ~0.6 s, the first card in the
   first second; hooks 12–20 s, steps as long as Touro's explanations.
3. **One brand, every time.** Archivo, black and yellow, from sc-capoeira.de. No ad-hoc styles.
4. **Repeatable.** Every choice is a rule, a type recipe or a decision. The same inputs render
   byte-identical outputs.
5. **Nothing is lost by accident.** Renders are versions, never overwritten. Deleting versions,
   archiving and deleting raw clips happen only when a user asks, in that order; archives are verified.
6. **Private by default.** Footage, renders and personal paths never go to GitHub; GPS and device
   metadata are stripped. Friends reach only gold.
7. **Built to be extended by many people.** Split by area, validated, tested; `main` only by green PRs.
8. **Say what didn't work, and why.** Every failure shows in a light red box with its reason in plain
   words and what to try; a click never does nothing.

## Feature map

| Feature | Status |
|---|---|
| Brand text cards (kicker + key word, marker, arc swing); snap shrink, beats, kick exits; numbered steps | built |
| Instagram covers from a real frame + the name card, never generated (`thumbnail`); users pick the frame in Clips (`covers`) | built |
| Video types `sequence` and `educational`; cutting, joining, slow-motion hooks, grading, any iPhone source | built |
| Annotation + review page: user keeps/rejects/trims shots; rejections become lessons (`annotate`, `review`) | built |
| Versioned renders, cleanup and cold archive on request (`clean`, `archive`) | built |
| Layers in a shared Google Drive: raw footage in bronze, cut segments in silver, every version in gold, as the one store (`store`, `migrate`, `slice`, `segment`, `drop`, `archive` by layer and date) | built |
| Collaboration: validation, decisions, tests, CI, protected `main` | built |
| Fun camera moments: Claude spots them on a `sheet`, the user keeps them (`fun`), an edit may close on one | built |
| Fully automatic cut and kick detection (no frame check by Claude) | next: peaks fire on turns too, so frames are still checked |
| More video types (e.g. roda highlights, music-synced); named steps ("aú") via a clip's `text` | later / ready |
| One platform (`studio`, or its link installed as a Mac app): Ingest (+ phone, into bronze/inbox), Clips, Edits, Share (`share`), Jobs (`jobs`); new results show by themselves (`watch`) | built, second iteration |

## Not in scope (for now)

- Music, voice-over or subtitles of speech; posting to Instagram on the user's behalf.
- Brands other than Simplesmente Capoeira: a second brand would be a product decision, not an edit option.
