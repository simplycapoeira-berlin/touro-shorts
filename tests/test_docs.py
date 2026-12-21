"""The docs stay true and small: they are checked against the code like the code itself.

The decision area files are living docs too: budgeted and checked like the others.
"""

import json
import re
from pathlib import Path

import pytest

from touro_shorts import cli, models

ROOT = Path(__file__).parents[1]
# Line budgets for the living docs. Growing one is a visible change in the pull request: first
# cut what is duplicated or stale. Raising a budget needs a decision (AGENTS.md).
BUDGETS = {
    "README.md": 115,
    "STYLE.md": 155,
    "PRODUCT.md": 90,
    "AGENTS.md": 61,
    "CLAUDE.md": 6,
    "decisions/README.md": 35,
    "decisions/style.md": 45,
    "decisions/video-type.md": 45,
    "decisions/pipeline.md": 35,
    "decisions/archive.md": 25,
    "decisions/process.md": 90,
    "decisions/sharing.md": 32,
    "decisions/store.md": 40,
    ".claude/skills/capoeira-shorts/SKILL.md": 50,
    ".claude/skills/coding-principles/SKILL.md": 50,
    ".claude/skills/projectify/SKILL.md": 50,
    ".claude/skills/movement-videos/SKILL.md": 50,
    ".claude/skills/ship-work/SKILL.md": 50,
    ".claude/skills/sync-wall/SKILL.md": 30,
    ".github/pull_request_template.md": 15,
}
DOCS = {name: (ROOT / name).read_text() for name in BUDGETS}
REPO_PATH = re.compile(r"`((?:src|tests|edits|decisions|docs|\.claude|\.github)/[^`<>*\s]*)`")
LINK = re.compile(r"\]\(([^)#\s]+)")


@pytest.mark.parametrize("name", BUDGETS)
def test_doc_within_budget(name):
    lines = len(DOCS[name].splitlines())
    assert lines <= BUDGETS[name], f"{name} has {lines} lines (budget {BUDGETS[name]}): cut duplication first"


def test_every_living_doc_is_budgeted():
    living = {str(p.relative_to(ROOT)) for p in ROOT.glob("*.md")} | {
        str(p.relative_to(ROOT)) for p in (ROOT / ".claude/skills").glob("*/SKILL.md")
    }
    assert living <= set(BUDGETS), f"add a budget for {sorted(living - set(BUDGETS))}"


@pytest.mark.parametrize("name", BUDGETS)
def test_named_files_exist(name):
    text, base = DOCS[name], (ROOT / name).parent
    links = [base / t for t in LINK.findall(text) if "://" not in t]
    paths = [ROOT / t for t in REPO_PATH.findall(text)]
    missing = [str(p.relative_to(ROOT)) for p in links + paths if not p.exists()]
    assert not missing, f"{name} names files that don't exist: {missing}"


@pytest.mark.parametrize("name", BUDGETS)
def test_named_commands_exist(name):
    used = set(re.findall(r"(?:run |`)touro-shorts (\w+)", DOCS[name]))  # invoked or in code, not prose
    assert used <= set(cli.COMMANDS), f"{name} uses unknown commands {sorted(used - set(cli.COMMANDS))}"


def test_agents_md_lists_every_skill_and_each_says_when():
    for skill in (ROOT / ".claude/skills").glob("*/SKILL.md"):
        front = skill.read_text().split("---")[1]
        assert f"name: {skill.parent.name}" in front, f"{skill}: name differs from its folder"
        assert "Use " in front, f"{skill}: the description says when to use it"
        assert f"- `{skill.parent.name}`:" in DOCS["AGENTS.md"], f"AGENTS.md lists {skill.parent.name}"


def test_example_edits_are_valid():
    blocks = [b for text in DOCS.values() for b in re.findall(r"```json\n(.*?)```", text, re.S)]
    assert blocks, "the README shows an example edit"
    for block in blocks:
        assert models.problems(json.loads(block)) == [], block
