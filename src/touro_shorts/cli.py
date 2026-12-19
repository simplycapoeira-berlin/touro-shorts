"""touro-shorts: turn raw capoeira clips into a finished vertical short.

Usage:
    touro-shorts peaks <clip>                  # strongest motion moments, to time cuts and cards
    touro-shorts render <edit.json>            # render a new version: out/<project>/<name>-v<n>.mp4
    touro-shorts clean <edit.json> [version]   # keep one version (default: latest), delete the others
    touro-shorts archive <edit.json> <folder>  # copy inputs, kept render and edit to <folder>/<edit name>/
    touro-shorts push <project> bronze|gold    # copy raw clips (in/) to bronze or every version (out/) to gold
    touro-shorts slice <project>               # cut the kept segments into silver, with segments.json
    touro-shorts segment <shoot> <i> <start> <end> [keep|reject]  # change one segment, cut silver again
    touro-shorts share <project> <file>        # a render and its newest cover, or one cover, to gold now
    touro-shorts drop <project> <file>         # remove one version or cover, in out/ and in gold
    touro-shorts jobs                          # the platform's history: every step, newest first, as JSON
    touro-shorts drive [folder]                # find the shared Drive folder (bronze, silver, gold), remember it
    touro-shorts store <folder>                # make the shared Drive folder this computer's store
    touro-shorts migrate                       # copy data/ into the store, verified (raw, renders, edits, labels)
    touro-shorts collect                       # bring clips dropped in the Drive inbox (bronze/inbox/) into in/
    touro-shorts annotate <shoot> <clip>...    # candidate segments of new clips: annotations/<shoot>.json
    touro-shorts sheet <clip>                  # one frame per second with times, to spot fun moments: out/sheets/
    touro-shorts review <annotations.json>     # opens a local page to keep, reject, trim, tag, teach
    touro-shorts sort <annotations.json>       # move tagged clips from in/ into projects/<project>/in/
    touro-shorts thumbnail <edit.json> [t]     # Instagram cover: a real frame + the move's name card
    touro-shorts studio [port]                 # opens the studio: drop clips, chat with Claude, see versions
    touro-shorts state                         # what the studio shows, as JSON (for its desktop app)
    touro-shorts chat [session] < message      # one studio chat turn, as JSON lines (for its desktop app)

The edit file format is in the README; the design rules behind it are in STYLE.md.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from . import (
    annotations,
    archive,
    cards,
    clips,
    jobs,
    layers,
    models,
    projects,
    review,
    store,
    studio,
    thumbnail,
    timeline,
    versions,
)

W, H = cards.W, cards.H


def render(edit_path):
    edit = models.load(edit_path)
    output = timeline.source(edit["output"])
    output.parent.mkdir(parents=True, exist_ok=True)
    previous, dst = versions.latest(output), versions.next_path(output)
    cut = dst.with_suffix(".timeline.mp4")
    timeline.assemble(models.play_clips(edit), edit.get("brightness", 0), cut)
    placed = [(cards.compose(c, i), c) for i, c in enumerate(models.edit_cards(edit))]
    fps = timeline.FPS
    metadata = json.dumps(
        {
            "type": edit["type"],
            "edit": Path(edit_path).name,
            "clips": [Path(c["src"]).name for c in edit["clips"]],
            "text": [c["text"] for _, c in placed],
        }
    )

    decode = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(cut), "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE
    )
    encode = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{W}x{H}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-i",
            str(cut),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            "-metadata",
            f"genre={edit['type']}",
            "-metadata",
            f"comment={metadata}",
            str(dst),
        ],
        stdin=subprocess.PIPE,
    )

    frame_bytes, index = W * H * 4, 0
    while chunk := decode.stdout.read(frame_bytes):
        if len(chunk) < frame_bytes:
            break
        frame = Image.frombuffer("RGBA", (W, H), chunk)
        for g, card in placed:
            frame = cards.overlay_card(frame, g, card, index / fps)
        encode.stdin.write(frame.tobytes())
        index += 1
    encode.stdin.close()
    if encode.wait() != 0:
        sys.exit("ffmpeg encode failed")
    cut.unlink()
    if previous and previous.read_bytes() == dst.read_bytes():
        dst.unlink()  # deterministic: an unchanged edit would only duplicate the latest version
        print(f"{previous}  (unchanged, no new version)")
        return previous
    print(f"{dst}  ({index} frames, {edit['type']})")
    return dst


def motion_peaks(clip, top=6):
    """The strongest motion moments (seconds, energy): mean frame difference, smoothed over 0.3 s."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(clip), "-vf", "scale=90:160,fps=30,format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
    ).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(np.float32)
    energy = np.convolve(np.abs(np.diff(frames, axis=0)).mean((1, 2)), np.ones(9) / 9, "same")
    chosen = []  # strongest frames first, at least 1 s apart so one pass is reported once
    for i in np.argsort(-energy):
        if all(abs(i - j) >= 30 for j in chosen):
            chosen.append(i)
        if len(chosen) == top:
            break
    return [(i / 30, float(energy[i])) for i in sorted(chosen)]


def peaks(clip):
    for t, energy in motion_peaks(timeline.source(clip)):
        print(f"{t:5.2f}s  {'#' * int(energy * 4)}")


def annotate(shoot, *clips):
    """Add unlabelled candidates for clips the shoot's annotation file doesn't cover yet."""
    path = f"annotations/{shoot}.json"
    data = annotations.load(path) if timeline.source(path).exists() else {"shoot": shoot, "segments": []}
    for clip in clips:
        times = [t for t, _ in motion_peaks(timeline.source(clip))]
        print(f"{clip}: {annotations.add_candidates(data, clip, times, timeline.duration(timeline.source(clip)))} new")
    annotations.save(path, data, annotations.lessons())
    print(f"{path}: label the candidates from frames, then: touro-shorts review {path}")


def clean(edit_path, keep=None):
    """Keep one version of the edit's render (default: the latest) and delete the others."""
    output = timeline.source(models.load(edit_path)["output"])
    before = versions.all_versions(output)
    kept = versions.prune(output, keep)
    print(f"kept {kept.name}; deleted {len(before) - 1} other version(s)")


def archive_edit(edit_path, folder):
    """Archive a rendered edit to <folder>/<edit name>/: raw source clips in inputs/, plus the
    render and the edit file. The folder must already exist (e.g. a synced Google Drive folder),
    so a mistyped path fails instead of silently creating a local copy."""
    root = Path(os.path.expanduser(os.path.expandvars(folder)))  # outside the data folder
    if not root.is_dir():
        sys.exit(f"archive folder not found: {root} (is Google Drive for desktop running?)")
    edit = models.load(edit_path)
    render_path = versions.latest(timeline.source(edit["output"]))
    if render_path is None:
        sys.exit(f"render {edit['output']} first: the archive keeps inputs and output together")
    dest = root / Path(edit_path).stem
    clips = archive.archive([timeline.source(c["src"]) for c in edit["clips"]], dest / "inputs")
    files = archive.archive([render_path, timeline.source(edit_path)], dest)
    print(f"{dest}  ({len(clips)} inputs + {len(files)} files, sha256-verified; in/ untouched)")


def chat(session=None):
    for event in studio.chat(sys.stdin.read(), session):
        print(json.dumps(event), flush=True)


COMMANDS = {  # name: (function, fewest arguments, most arguments)
    "render": (render, 1, 1),
    "peaks": (peaks, 1, 1),
    "clean": (clean, 1, 2),
    "archive": (archive_edit, 2, 2),
    "push": (layers.push, 2, 2),
    "slice": (clips.slice, 1, 1),
    "segment": (clips.segment, 4, 5),
    "share": (layers.share, 2, 2),
    "drop": (layers.drop, 2, 2),
    "jobs": (lambda: print(json.dumps(jobs.recent())), 0, 0),
    "collect": (layers.collect, 0, 0),
    "drive": (layers.link, 0, 1),
    "store": (store.init, 1, 1),
    "migrate": (store.migrate, 0, 0),
    "annotate": (annotate, 2, 999),
    "sheet": (lambda clip: print(annotations.sheet(clip)), 1, 1),
    "review": (review.serve, 1, 2),
    "sort": (projects.sort, 1, 1),
    "thumbnail": (thumbnail.make, 1, 2),
    "studio": (studio.serve, 0, 1),
    "state": (lambda: print(json.dumps(studio.state())), 0, 0),
    "chat": (chat, 0, 1),
}


def main():
    command, least, most = COMMANDS.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, 0, 0))
    if command is None or not least <= len(sys.argv) - 2 <= most:
        sys.exit(__doc__)
    jobs.run(sys.argv[1], command, *sys.argv[2:])
