"""touro-shorts: turn raw capoeira clips into a finished vertical short.

Usage:
    touro-shorts peaks <clip>                  # strongest motion moments, to time cuts and cards
    touro-shorts render <edit.json>            # render a new version: gold/<project>/<name>-v<n>.mp4
    touro-shorts clean <edit.json> [version]   # keep one version (default: latest), delete the others
    touro-shorts archive <name> <layer|all> [<project>|<yymmdd-yymmdd>...] [plan] [remove]
                                               # copy layers to archive/<name>/, verified; remove only if asked
    touro-shorts slice <project>               # cut the kept segments into silver, with segments.json
    touro-shorts segment <shoot> <i> <start> <end> [keep|reject] [<src>@<start>-<end>]
                                               # change one segment as last seen, cut silver again
    touro-shorts tag <shoot> <i> <label> <tag,tag> [<src>@<start>-<end>]
                                               # label and tag a segment; a new tag joins tags.json
    touro-shorts share <project> <file>        # check a render or cover in gold before the Share wall
    touro-shorts drop <project> <file>         # remove one version or cover from gold
    touro-shorts jobs                          # the platform's history: every step, newest first, as JSON
    touro-shorts store [folder]                # find (or start) the shared store, remember it
    touro-shorts check                         # every edit in the store against the rules
    touro-shorts migrate [folder]              # copy data/ into the store, verified (raw, renders, edits, labels)
    touro-shorts annotate <shoot> <clip>...    # candidate segments of new clips: silver/annotations/<shoot>.json
    touro-shorts sheet <clip>                  # one frame per second with times, to spot fun moments: silver/sheets/
    touro-shorts review <annotations.json>     # opens a local page to keep, reject, trim, tag, teach
    touro-shorts sort <annotations.json>       # move tagged clips from bronze/inbox/ into bronze/<project>/
    touro-shorts thumbnail <edit.json> [t] [<clip>]
                                               # Instagram cover: a real frame + the move's name card
    touro-shorts covers <project>              # the videos and cuts to pick a cover's frame from, as JSON
    touro-shorts studio [port]                 # opens the studio: drop clips, pick segments, see versions
    touro-shorts state                         # what the studio shows, as JSON (for its desktop app)
    touro-shorts stamp | watch                 # the store's stamp, once or on every change (new results)
    touro-shorts preview <clip>                # a small copy that plays in the desktop app: silver/previews/
    touro-shorts pictures                      # a frame of its own footage for each project without a cover

The edit file format is in the README; the design rules behind it are in STYLE.md.
"""

import json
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
    data,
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
    timeline.assemble(models.play_clips(edit), edit.get("brightness", 0), cut, edit.get("shadows", 0))
    shown = models.edit_cards(edit)
    thumbnail.keep_clear(cut, shown)
    placed = [(cards.compose(c, i), c) for i, c in enumerate(shown)]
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
    path = f"silver/annotations/{shoot}.json"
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


def preview(clip):
    """Print where the clip's small preview is in the store, making it the first time."""
    if not timeline.source(clip).is_file():
        sys.exit(f"{clip} isn't in the store on this computer: Google Drive may still be downloading it")
    small = review.preview(clip)
    if small == timeline.source(clip):
        sys.exit(f"ffmpeg couldn't make a small copy of {clip}: is ffmpeg installed (brew install ffmpeg)?")
    print(data.rel(small))


COMMANDS = {  # name: (function, fewest arguments, most arguments)
    "render": (render, 1, 1),
    "peaks": (peaks, 1, 1),
    "clean": (clean, 1, 2),
    "archive": (archive.archive_layers, 2, 99),
    "slice": (clips.slice, 1, 1),
    "segment": (clips.segment, 4, 6),
    "tag": (clips.tag, 4, 5),
    "share": (layers.share, 2, 2),
    "drop": (layers.drop, 2, 2),
    "jobs": (lambda: print(json.dumps(jobs.recent())), 0, 0),
    "store": (store.init, 0, 1),
    "migrate": (store.migrate, 0, 1),
    "check": (models.check, 0, 0),
    "annotate": (annotate, 2, 999),
    "sheet": (lambda clip: print(annotations.sheet(clip)), 1, 1),
    "review": (review.serve, 1, 2),
    "sort": (projects.sort, 1, 1),
    "thumbnail": (thumbnail.make, 1, 3),
    "covers": (thumbnail.covers, 1, 1),
    "studio": (studio.serve, 0, 1),
    "state": (lambda: print(json.dumps(studio.state())), 0, 0),
    "stamp": (lambda: print(json.dumps({"stamp": store.stamp()})), 0, 0),
    "watch": (studio.watch, 0, 0),
    "preview": (preview, 1, 1),
    "pictures": (studio.illustrate, 0, 0),
}


def main():
    command, least, most = COMMANDS.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, 0, 0))
    if command is None or not least <= len(sys.argv) - 2 <= most:
        sys.exit(__doc__)
    jobs.run(sys.argv[1], command, *sys.argv[2:])
