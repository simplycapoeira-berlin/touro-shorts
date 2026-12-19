# Product design

**touro-shorts is an AI editing assistant for capoeira video editors.** An editor brings raw clips
and a few words. In the studio they tell Claude what they want, by typing or speaking, and get finished,
brand-consistent Instagram shorts in which the text moves with the capoeira. The same inputs
always give the same video.

This file describes *what* the product is and *why*. [STYLE.md](STYLE.md) holds the current
visual rules, [decisions/](decisions/) the history of every choice, and the code how it works.

## Who it is for

- **Capoeira groups and schools** (first: Simplesmente Capoeira) that post short movement videos
  and want them to look like their brand, every time.
- **Editors** in those groups: people who know capoeira but not video tools. They talk to Claude
  instead of learning an editor.
- **Players on camera** (first: Touro). Their movement is the content. The product's job is to
  frame it, never to cover it.
- **Developers and contributors** who extend the product through Claude, in parallel, on GitHub.

## What a user does

1. **Bring footage.** Drop raw clips on the studio (they land in `data/in/`) and press Projectify: Claude says what each shows, groups them into projects with a goal, annotates and tags them, you check the
   picks on the review page, and `sort` moves each clip into `data/projects/<project>/in/`.
2. **Say what you want.** For example: "a sequence with *it is not about talent / it is about
   practice*", or "an educational video of these five steps".
3. **Get a version.** Claude classifies the clips into a video type, finds the moves, cuts,
   times the text to the kicks, checks the frames, and renders `data/projects/<project>/out/<edit>-v1.mp4`.
4. **Give feedback, get the next version.** Each round adds a new version (`-v2`, `-v3`, …); nothing
   is overwritten. Each round's design choice is written down as a decision.
5. **Finish.** When the user is happy, they tell Claude which version to keep. Claude deletes the
   other versions and, if asked, archives inputs + kept version + edit to cold storage (e.g.
   Google Drive). Raw clips are deleted only on the user's explicit instruction, after the
   archive succeeded.

## Core concepts

| Concept | What it is | Where |
|---|---|---|
| **Video type** (model) | The kind of video and its recipe: `sequence` (hook + flowing sequence) or `educational`, which makes three videos from every movement (steps, fail, hook). In output metadata. | `models.py`, STYLE.md §8 |
| **Edit** | One video, described as data: type, clips, text cards, grade. Validated before anything runs. | `data/projects/*/*.json`, `models.py` |
| **Clip / hook / intro** | Cuts from raw footage. The first clip of a multi-clip video is the hook. An intro is a step's finger count. | `timeline.py` |
| **Card** | A sentence on screen: a small kicker and a huge key word with the yellow marker. | `cards.py` |
| **Beat / kick** | A real movement moment. A beat makes the card pop; a kick knocks the text away. | `cards.py` |
| **Style spec** | The current brand and motion rules, derived from the website and user feedback. | STYLE.md |
| **Decision** | A Log entry per design choice (what was asked, by whom, what was decided) in its area file. | `decisions/` |
| **Version** | Every render is a new file; identical renders aren't duplicated. | `versions.py` |
| **Archive** | Verified cold storage of a finished edit. | `archive.py` |

## Product principles

1. **The movement leads.** Text appears when the body leaves space, reacts to kicks (beats),
   and is knocked away by them. It never blocks the player.
2. **Short attention.** Information arrives fast: readable within ~0.6 s, the first card in the
   first second, total 12–20 s.
3. **One brand, every time.** Archivo, black and yellow, from sc-capoeira.de. No ad-hoc styles.
4. **Repeatable.** Every choice is a rule, a type recipe or a decision. The same inputs render
   byte-identical outputs.
5. **Nothing is lost by accident.** Renders are versions, never overwritten. Deleting versions or
   raw clips and archiving only happen when a user asks. Archives are checksum-verified.
6. **Private by default.** Footage and renders never go to GitHub. GPS and device metadata are
   stripped. Personal paths never appear in committed files. Friends reach only the gold folder of
   the shared Drive.
7. **Built to be extended by many people.** Modules are split by area, edits are validated, and
   tests run in CI. `main` changes only through pull requests with green tests.

## Feature map

| Feature | Status |
|---|---|
| Brand text cards (kicker + key word, marker, arc swing); snap shrink, beats, kick exits | built |
| Instagram covers from a real frame + the name card, never generated (`thumbnail`) | built |
| Video types `sequence` and `educational`, recorded in output metadata | built |
| Cutting, joining, slow-motion hooks, grading, any iPhone source | built |
| Educational steps: finger count + move, automatic numbered cards | built |
| Annotation + review page: user keeps/rejects/trims shots; rejections become lessons (`annotate`, `review`) | built |
| Versioned renders and cleanup on request (`clean`) | built |
| Cold archive to a Google Drive folder (`archive`) | built, not yet used on a real Drive |
| Layers in a shared Google Drive: raw clips in bronze, renders in silver, chosen videos in gold, which friends open from the Shorts manager (`push`, `promote`) | built, not yet used on a real Drive |
| Collaboration: validation, decisions, tests, CI, protected `main` | built |
| Fun camera moments: Claude spots them on a `sheet`, the user keeps them (`fun`), an edit may close on one | built |
| Fully automatic cut and kick detection (no frame check by Claude) | next: peaks fire on turns too, so frames are still checked |
| More video types (e.g. roda highlights, music-synced); named steps ("aú") via a clip's `text` | later / ready |
| Studio: one local page to drop clips, chat or speak with Claude, watch versions (`studio`, or as a Mac app installed from its claude.ai artifact) | built; feedback away from the editing computer is next |

## Not in scope (for now)

- Music, voice-over or subtitles of speech; posting to Instagram on the user's behalf.
- Brands other than Simplesmente Capoeira. The style is one brand. A second brand would be a
  product decision, not an edit option.
