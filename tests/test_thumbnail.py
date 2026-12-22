"""Covers: a real frame, the name card where it hides Touro least, always inside the profile grid."""

import json
import subprocess

import numpy as np
import pytest

from touro_shorts import cards, models, thumbnail


def test_card_goes_where_touro_is_not():
    mask = np.zeros((cards.H // thumbnail.LOW, cards.W // thumbnail.LOW), bool)
    mask[: cards.H // thumbnail.LOW // 2] = True  # Touro fills the top half
    box = (72, 280, 1008, 560)
    dy = thumbnail.least_covered(mask, box)
    top, bottom = box[1] + dy, box[3] + dy
    assert top >= cards.H // 2 - thumbnail.LOW  # moved below him...
    assert thumbnail.GRID[0] <= top and bottom <= thumbnail.GRID[1]  # ...and still inside the grid crop


def test_a_sharp_frame_beats_a_blurred_one():
    rng = np.random.default_rng(0)
    sharp = rng.integers(0, 255, (64, 64, 3)).astype(np.uint8)
    blurred = np.full_like(sharp, 128)
    assert thumbnail.sharpness(sharp) > thumbnail.sharpness(blurred)


def test_the_cover_names_the_full_move_not_the_fail():
    edit = {
        "clips": [
            {"src": "a", "start": 1.0, "end": 3.0, "hook": True, "text": "Not like this"},
            {"src": "b", "start": 5.0, "end": 8.0, "outro": True, "text": "Esquiva na cadeira", "kick_at": 1.2},
        ]
    }
    clip, name, peak = thumbnail.subject(edit)
    assert name == "Esquiva na cadeira" and peak == 6.2


def test_a_fail_hook_without_outro_covers_the_last_step():
    edit = {
        "clips": [
            {"src": "a", "start": 1.0, "end": 3.0, "hook": True, "text": "Not like this"},
            {"src": "b", "start": 5.0, "end": 8.0, "count": 1, "move": "queixada"},
        ]
    }
    clip, name, peak = thumbnail.subject(edit)
    assert clip["src"] == "b" and name == "Like this: queixada" and peak == 5.0 + models.PEAK_LEAD


def test_the_poster_shows_the_hook_move_once_its_card_is_gone():
    hook = {
        "src": "a",
        "start": 2.4,
        "end": 5.2,
        "hook": True,
        "text": "Like this: aú",
        "kick": "right",
        "kick_at": 1.1,
    }
    edit = {"type": "educational", "clips": [hook]}
    at = thumbnail.moment(edit, 2.8)
    (card,) = models.edit_cards(edit)
    assert cards.gone(card) < at < cards.gone(card) + 0.1, "the first frame after the kick knocked the card away"
    assert thumbnail.moment({"type": "educational", "clips": [hook], "cards": []}, 2.8) == 1.1, "no card: the peak"


@pytest.fixture
def counted(tmp_path, monkeypatch):
    """A project whose clip gets brighter by 8 every frame, so a frame says which one it is."""
    monkeypatch.setenv("TOURO_DATA", str(tmp_path))
    clip = tmp_path / "bronze/armada/IMG_1.MOV"
    edits = tmp_path / "gold/armada/edits"
    clip.parent.mkdir(parents=True)
    edits.mkdir(parents=True)
    frames = ["-f", "lavfi", "-i", "color=black:s=108x192:r=30,format=gray,geq=lum='8*N'", "-f", "lavfi", "-i", "sine"]
    codecs = ["-t", "1", "-c:v", "libx264", "-crf", "1", "-pix_fmt", "yuv420p", "-c:a", "aac"]
    subprocess.run(["ffmpeg", "-v", "error", *frames, *codecs, str(clip)], check=True)
    hook = {"src": "bronze/armada/IMG_1.MOV", "start": 0.1, "end": 0.9, "hook": True, "text": "Like this: armada"}
    edit = {"type": "educational", "clips": [hook | {"kick": "left", "kick_at": 0.6}], "output": "gold/armada/a.mp4"}
    (edits / "a.json").write_text(json.dumps(edit))
    return edit


@pytest.mark.parametrize("frame", [0, 1, 2, 10, 20, 29])
def test_the_picked_frame_is_the_one_in_the_cover(counted, frame):
    level = lambda n: thumbnail.frame_at("bronze/armada/IMG_1.MOV", n / 30, 0).mean()  # noqa: E731
    first = level(0)
    assert round((level(round(frame, 3)) - first) / (level(10) - first) * 10) == frame


def test_past_the_end_says_so(counted):
    with pytest.raises(SystemExit):
        thumbnail.frame_at("bronze/armada/IMG_1.MOV", 5.0, 0)


def test_the_picker_offers_each_edits_parts_and_says_why_one_has_no_cover(counted, tmp_path, capsys):
    broken = counted | {"type": "nothing", "output": "gold/armada/b.mp4"}
    (tmp_path / "gold/armada/edits/b.json").write_text(json.dumps(broken))
    thumbnail.covers("armada")
    b, a = json.loads(capsys.readouterr().out)
    assert '"type" must be one of' in b["problem"] and b["title"] == "b"
    assert (a["name"], a["at"], a["src"]) == ("Like this: armada", 0.7, "bronze/armada/IMG_1.MOV")
    assert a["parts"] == [{"part": "Hook", "src": a["src"], "start": 0.1, "end": 0.9}] and "problem" not in a


def still_gym_with(x0, x1, y0, y1, n=6):
    """Small frames of a still gym where someone moves inside the given full-size box."""
    rng = np.random.default_rng(0)
    frames = np.full((n, cards.H // thumbnail.LOW, cards.W // thumbnail.LOW, 3), 120, np.uint8)
    for f in frames:
        f[y0 // 4 : y1 // 4, x0 // 4 : x1 // 4] = rng.integers(0, 255, (3,))
    return frames


def test_text_stays_off_the_performer():
    # the user: "please avoid texts overlapping with Nego ... we should avoid shadowing the performer"
    body = thumbnail.performer(still_gym_with(380, 700, 300, 1500))
    assert body[0] <= 380 and body[2] >= 700 and body[1] <= 300, "the box holds where he moves"
    card = {"text": "Pisão rodado", "in": 0.0, "hit": 0.5, "out": 2.0}
    side, top, scale = thumbnail.clear_place(body, thumbnail.places(card, 0))
    assert scale < 1, "no full-size place is clear beside a performer in the middle: it gets smaller"
    below = thumbnail.clear_place((380, 900, 700, 1500), thumbnail.places(card, 0))
    assert below == ("left", cards.TEXT_TOP, 1.0), "room above the performer: it stays where it was"
    assert thumbnail.performer(still_gym_with(0, 0, 0, 0)) is None, "nobody moves: the card keeps its place"
