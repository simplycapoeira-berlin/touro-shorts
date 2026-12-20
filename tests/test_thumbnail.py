"""Covers: a real frame, the name card where it hides Touro least, always inside the profile grid."""

import numpy as np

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
