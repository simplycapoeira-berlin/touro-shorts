"""Decision files follow decisions/README.md: one file per area, each with its reasons, its
mistakes not to repeat and a log of dated entries, so the history stays readable."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1] / "decisions"
AREAS = ["style", "video-type", "pipeline", "archive", "process", "sharing", "store"]
ENTRY = re.compile(r"^### (\d{4}-\d{2}-\d{2}): .+ \(.+\)$")


def test_one_file_per_area():
    files = {p.stem for p in ROOT.glob("*.md")} - {"README"}
    assert files == set(AREAS), "decisions/ holds exactly one file per area (see decisions/README.md)"


@pytest.mark.parametrize("area", AREAS)
def test_area_format(area):
    text = (ROOT / f"{area}.md").read_text()
    assert re.search(r"^## Why .+ this way$", text, re.M) and "## Mistakes not to repeat" in text
    log = text.split("\n## Log\n")
    assert len(log) == 2, "one Log section, last"
    entries = log[1].split("\n### ")[1:]
    dates = []
    for entry in entries:
        head = ENTRY.match("### " + entry.splitlines()[0])
        assert head, f"entry heading: ### <yyyy-mm-dd>: <title> (<requester>), got {entry.splitlines()[0]!r}"
        assert "**Feedback:**" in entry and "**Decision:**" in entry
        dates.append(head.group(1))
    assert dates == sorted(dates), "Log entries are oldest first"
