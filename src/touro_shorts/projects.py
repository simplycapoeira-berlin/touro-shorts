"""Projects: one folder per shared video, holding everything about it.

    projects/<project>/<yymmdd>-<name>.json   its edits (committed)
    projects/<project>/in/                     its raw clips (never committed)
    projects/<project>/out/                    its renders, versioned (never committed)

<project> is `<yymmdd>-<move>`, the shoot date first, so folders sort in shoot order.

All inside the data folder (`data.py`). New footage lands in `in/`, the inbox. Claude tags each
annotated segment with the project it is for, the user checks the tags on the review page, and
`touro-shorts sort` moves every tagged clip into its project and rewrites its path in the
annotation and edit files. A clip that two projects use lives in the first one; the other's edits
point to it there.
"""

from pathlib import Path

from . import annotations, data, timeline

ROOT = Path("projects")  # in the data folder
INBOX = "in/"


def move_clip(src, project):
    """Move one clip into a project; every annotation and edit file that names it follows."""
    new = f"{ROOT}/{project}/in/{Path(src).name}"
    dst = data.path(new)
    dst.parent.mkdir(parents=True, exist_ok=True)
    timeline.source(src).rename(dst)  # same disk: a rename, nothing is copied
    for file in [*data.path("annotations").glob("*.json"), *data.path(ROOT).glob("*/*.json")]:
        text = file.read_text()
        if f'"{src}"' in text:
            annotations.write(file, text.replace(f'"{src}"', f'"{new}"'))
    return new


def sort(path):
    """Move every inbox clip of a shoot into the project its segments are tagged with (first tag wins;
    rejected segments don't count). Clips that aren't on this computer are skipped and listed."""
    targets: dict[str, str] = {}
    for s in annotations.load(path)["segments"]:
        if s["src"].startswith(INBOX) and s.get("project") and s.get("verdict") != "reject":
            targets.setdefault(s["src"], s["project"])
    for src, project in targets.items():
        if timeline.source(src).exists():
            print(f"{src} -> {move_clip(src, project)}")
        else:
            print(f"{src}: not on this computer, skipped")
