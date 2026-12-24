"""The rules in models.problems catch the mistakes collaborators are likely to make."""

import copy

import pytest

from touro_shorts import cards, models

GOOD = {
    "type": "sequence",
    "clips": [
        {"src": "in/a.mov", "start": 1.0, "end": 2.0, "speed": 0.5, "hook": True},
        {"src": "in/a.mov", "start": 0, "end": 10},
    ],
    "output": "out/a.mp4",
    "cards": [{"text": "It is not about talent", "in": 0.5, "hit": 1.1, "out": 4.0, "kick": "left"}],
}


def broken(change):
    edit = copy.deepcopy(GOOD)
    change(edit)
    return models.problems(edit)


def test_good_edit_passes():
    assert models.problems(GOOD) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda e: e.update(type="vlog"), '"type" must be one of'),
        (lambda e: e.update(brightnes=-0.1), "unknown edit keys"),
        (lambda e: e.update(brightness=-0.5), "subtle grade"),
        (lambda e: e.pop("output"), 'needs "clips" and "output"'),
        (lambda e: e["clips"][0].update(sped=0.5), "unknown clip keys"),
        (lambda e: e["clips"][0].update(speed=0.25), "speed must be 0.5..2"),
        (lambda e: e["clips"][1].update(start=12), "start must be before end"),
        (lambda e: e["clips"][0].pop("hook"), "opens with a hook"),
        (lambda e: e["clips"][0].update(speed=1), "sequence hook plays in slow motion"),
        (
            lambda e: e["clips"].append({"src": "in/a.mov", "start": 0, "end": 1, "speed": 0.5, "hook": True}),
            "come first",
        ),
        (lambda e: e["cards"][0].update(kik="left"), "unknown card keys"),
        (lambda e: e["cards"][0].update(text="talent"), "2..6 words"),
        (lambda e: e["cards"][0].update(hit=0.4), "in < hit < out"),
        (lambda e: e["cards"][0].update(hit=2.0), "lands too late"),
        (lambda e: e["cards"][0].update(kick="up"), 'kick is "left" or "right"'),
        (lambda e: e["cards"][0].update(shrink=9.0), "shrink must fall between"),
        (lambda e: e["cards"][0].update(beats=[3.0, 2.0]), "beats are move moments"),
        (lambda e: e["cards"][0].update(beats=[0.2]), "beats are move moments"),
        (
            lambda e: e["cards"][0].update(
                text="Supercalifragilistic extraordinarily ridiculously long kicker words here"
            ),
            "safe width",
        ),
    ],
)
def test_rule_is_enforced(change, expected):
    found = broken(change)
    assert any(expected in message for message in found), found


def test_educational_steps_need_explicit_cuts_and_a_short_finger_count():
    edit = {
        "type": "educational",
        "output": "out/s.mp4",
        "clips": [{"src": "in/a.mov", "intro": [0.2, 3.0], "start": 4.0}],
    }
    found = " ".join(models.problems(edit))
    assert "explicit cuts" in found and "finger count" in found


def test_educational_cards_are_generated_per_step():
    edit = {
        "type": "educational",
        "output": "out/s.mp4",
        "clips": [
            {"src": "in/a.mov", "start": 4.0, "end": 5.5, "hook": True},
            {"src": "in/a.mov", "intro": [1.0, 1.8], "start": 3.0, "end": 6.0, "count": 1},
            {"src": "in/b.mov", "start": 2.0, "end": 5.0, "text": "Step 2 aú", "count": 2, "landing": 4.0},
        ],
    }
    steps = models.edit_cards(edit)
    assert [s["text"] for s in steps] == ["In 2 steps", "Step 1", "Step 2 aú"]
    assert steps[1]["in"] == pytest.approx(1.5 + models.STEP_IN)  # after the 1.5 s hook
    assert steps[2]["in"] == pytest.approx(1.5 + 0.8 + 3.0 + models.STEP_IN)  # after step 1's intro + move
    assert models.problems(edit) == []


def test_load_lists_every_problem_and_exits(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"type": "vlog", "clip": []}')
    with pytest.raises(SystemExit) as stop:
        models.load(path)
    assert "rule(s)" in str(stop.value) and '"type"' in str(stop.value) and "unknown edit keys" in str(stop.value)


def test_educational_hook_gets_a_first_frame_card_and_steps_get_their_peak_as_beat():
    edit = {
        "type": "educational",
        "output": "out/s.mp4",
        "clips": [
            {"src": "in/a.mov", "start": 4.0, "end": 6.0, "hook": True},
            {"src": "in/a.mov", "intro": [1.0, 1.8], "start": 3.0, "end": 5.8, "count": 1, "landing": 5.0},
        ],
    }
    hook_card, step = models.edit_cards(edit)
    assert hook_card["text"] == "In 1 steps" and hook_card["in"] == 0.0, "text from the first frame"
    assert hook_card["shrink"] == models.HOOK_SHRINK, "then snaps small, out of the hook move's way"
    assert step["text"] == "Step 1" and step["in"] == pytest.approx(2.0 + models.STEP_IN)
    assert step["beats"] == [pytest.approx(2.0 + 0.8 + models.PEAK_LEAD)]  # hook + intro + lead to the peak
    assert models.problems(edit) == []


def test_educational_hook_keeps_real_speed():
    edit = {
        "type": "educational",
        "output": "out/s.mp4",
        "clips": [
            {"src": "in/a.mov", "start": 4.0, "end": 5.0, "speed": 0.5, "hook": True},
            {"src": "in/a.mov", "intro": [1.0, 1.8], "start": 3.0, "end": 5.8, "count": 1, "landing": 5.0},
        ],
    }
    assert any("real speed" in m for m in models.problems(edit))


def test_educational_hook_move_can_kick_its_card_away():
    hook = {"src": "in/a.mov", "start": 4.0, "end": 6.0, "hook": True, "kick": "right", "kick_at": 1.0}
    edit = {
        "type": "educational",
        "output": "out/s.mp4",
        "clips": [hook, {"src": "in/a.mov", "intro": [1.0, 1.8], "start": 3.0, "end": 5.8, "count": 1, "landing": 5.0}],
    }
    hook_card = models.edit_cards(edit)[0]
    assert (hook_card["kick"], hook_card["out"]) == ("right", 1.0), "knocked away at the impact"
    assert "shrink" not in hook_card, "kicked before it would snap small"
    assert models.problems(edit) == []
    assert "kick" not in models.play_clips(edit)[0], "the timeline never sees card fields"

    del hook["kick_at"]
    assert any("kick_at" in m for m in models.problems(edit))
    hook.update(kick_at=0.3)  # before the key word has landed
    assert any("in < hit < out" in m for m in models.problems(edit))


ARMADA: dict = {
    "type": "educational",
    "output": "out/s.mp4",
    "clips": [
        {"src": "in/f.mov", "start": 3.3, "end": 5.4, "hook": True, "text": "Not like this", "move": "fail"},
        {"src": "in/w.mov", "start": 0.1, "end": 2.1, "hook": True, "move": "wag and come here"},
        {
            "src": "in/s.mov",
            "intro": [3.5, 4.3],
            "start": 4.3,
            "end": 7.0,
            "count": 1,
            "move": "dodge",
            "hand": "right",
        },
        {"src": "in/s.mov", "intro": [8.2, 9.0], "start": 9.0, "end": 11.4, "count": 2, "move": "armada"},
    ],
}
ARMADA["clips"][-1]["landing"] = 10.6


def test_a_fail_hook_is_several_clips_under_one_card():
    hook_card, step1, _ = models.edit_cards(ARMADA)
    assert hook_card["text"] == "Not like this" and hook_card["out"] == pytest.approx(2.1 + 2.0 - models.HOOK_GAP)
    assert step1["in"] == pytest.approx(4.1 + models.STEP_IN), "steps start after every hook clip"
    assert step1["side"] == "left", "the card sits away from the raised hand"
    assert models.problems(ARMADA) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda c: c[2].update(count=2), 'needs "count": 1'),
        (lambda c: c[3].update(move="dodge"), "appears twice"),
        (lambda c: c[3].pop("landing"), "held landing"),
        (lambda c: c[3].update(landing=11.0), "held landing"),
        (lambda c: c[2].update(hand="up"), 'hand is "left" or "right"'),
        (lambda c: c[2].update(end=9.0), "split it"),  # step 1 runs on into the next count
        (lambda c: c[1].update(speed=0.5), "real speed"),
    ],
)
def test_footage_rules_catch_the_wrong_take(change, expected):
    edit = copy.deepcopy(ARMADA)
    change(edit["clips"])
    found = models.problems(edit)
    assert any(expected in message for message in found), found


def test_an_outro_shows_the_name_and_its_kick_knocks_it_away():
    edit = copy.deepcopy(ARMADA)
    outro = {"src": "in/o.mov", "start": 2.6, "end": 5.6, "outro": True, "text": "Like this: armada"}
    edit["clips"].append(dict(outro, kick="right", kick_at=1.3, move="armada, closing"))
    *_, last_step, card = models.edit_cards(edit)
    assert card["text"] == "Like this: armada" and card["kick"] == "right"
    assert card["out"] == pytest.approx(card["in"] + 1.3), "kick_at counts from the outro's own start"
    assert "beats" not in card and last_step["text"] == "Step 2"
    assert models.problems(edit) == []
    edit["clips"].insert(2, edit["clips"].pop())
    assert any("last clip" in m for m in models.problems(edit))


def test_a_hook_only_video_names_its_move():
    hook = {"src": "in/h.mov", "start": 1.0, "end": 4.0, "hook": True, "kick": "left", "kick_at": 1.0}
    edit = {"type": "educational", "output": "out/h.mp4", "clips": [hook]}
    assert any("names its move" in p for p in models.problems(edit))
    hook["text"] = "Queixada com martelo"
    assert models.problems(edit) == []


FUN = {"src": "in/n.mov", "start": 0.5, "end": 2.5, "fun": True}  # Nego crosses his arms at the camera


def test_a_fun_moment_closes_the_video_without_a_card():
    edit = copy.deepcopy(ARMADA)
    edit["clips"].append(dict(FUN))
    assert [c["text"] for c in models.edit_cards(edit)] == ["Not like this", "Step 1", "Step 2"]
    assert models.problems(edit) == []
    outro = {"src": "in/o.mov", "start": 2.6, "end": 5.6, "outro": True, "text": "Like this: armada"}
    edit["clips"].insert(-1, outro)  # the outro still closes the moves, the fun moment comes after it
    assert models.problems(edit) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda c: c.insert(2, dict(FUN)), "one fun moment at most, last"),
        (lambda c: c.extend([dict(FUN), dict(FUN)]), "one fun moment at most, last"),
        (lambda c: c.append(dict(FUN, speed=0.5)), "plain cut"),
        (lambda c: c.append(dict(FUN, text="Ha ha")), "plain cut"),
        (lambda c: c.append(dict(FUN, end=4.0)), "at most 2.5 s"),
    ],
)
def test_fun_moment_rules(change, expected):
    edit = copy.deepcopy(ARMADA)
    change(edit["clips"])
    found = models.problems(edit)
    assert any(expected in message for message in found), found


FINTA: dict = {  # the whole flow first, then each move of it alone, named
    "type": "flow",
    "output": "gold/261218-finta/f.mp4",
    "clips": [
        {"src": "bronze/261218-finta/a.mov", "start": 2.0, "end": 12.6, "hook": True, "text": "Fake the kick: finta"},
        {
            "src": "bronze/261218-finta/b.mov",
            "start": 2.8,
            "end": 6.3,
            "text": "Finta into queixada",
            "move": "queixada",
        },
        {"src": "bronze/261218-finta/b.mov", "start": 11.9, "end": 14.6, "text": "Finta into armada", "move": "armada"},
    ],
}


def test_a_flow_opens_with_the_whole_flow_then_names_each_move():
    hook, queixada, armada = models.edit_cards(FINTA)
    assert hook["text"] == "Fake the kick: finta" and hook["in"] == 0.0 and "shrink" in hook
    assert queixada["in"] == pytest.approx(10.6 + models.STEP_IN) and queixada["text"] == "Finta into queixada"
    assert queixada["beats"] == [pytest.approx(10.6 + models.PEAK_LEAD)], "the move's name pops on its peak"
    assert models.problems(FINTA) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda c: c[1].update(text="Show one kick"), "names its"),  # generic text that says nothing of the move
        (lambda c: c[1].update(text="Finta 2"), "names its"),  # a number, but not this part's place
        (lambda c: c[2].update(move="queixada", text="Again: queixada"), "appears twice"),
        (lambda c: c[1].update(count=1), "no steps"),
        (lambda c: c[2].update(end=19.0), "≤ 4.5 s"),
        (lambda c: c.pop(), "2..4 moves"),
        (lambda c: c[0].update(speed=0.5), "real speed"),
        (lambda c: c[1].update(src="bronze/261208-au/x.mov"), "another project's footage"),  # a take from a wrong split
        (lambda c: c[0].update(text="Move 9"), "not the move's name"),
        (lambda c: c.append(dict(c[0], text="Again")), "hook clips first"),  # the flow again at the end
    ],
)
def test_flow_rules_catch_random_moves_and_unrelated_text(change, expected):
    edit = copy.deepcopy(FINTA)
    change(edit["clips"])
    found = models.problems(edit)
    assert any(expected in message for message in found), found


def test_an_unnamed_project_gets_no_video_until_named():
    edit = dict(copy.deepcopy(FINTA), output="gold/261215-unnamed-6/x.mp4")
    for clip in edit["clips"]:
        clip["src"] = clip["src"].replace("261218-finta", "261215-unnamed-6")
    assert any("name the move before" in m for m in models.problems(edit))


def test_a_flow_may_count_its_parts_instead_of_fingers():
    counted = copy.deepcopy(FINTA)
    for n, part in enumerate(counted["clips"][1:], 1):
        part.update(
            text=f"Finta {n}",
        )  # the user: show them 1 2 3, from the slow take, without Touro's fingers
    assert models.problems(counted) == []
    assert [c["text"] for c in models.edit_cards(counted)[1:]] == ["Finta 1", "Finta 2"]


def test_a_flow_may_cut_the_ginga_between_its_moves():
    edit = copy.deepcopy(FINTA)  # the user: "they should be cut if there are ginga between", one take
    whole = edit["clips"].pop(0)
    rest = {k: v for k, v in whole.items() if k != "text"}  # the flow's card is on its first clip
    edit["clips"][:0] = [dict(whole, end=5.0), dict(rest, start=7.0, end=9.5)]
    assert models.problems(edit) == []


def test_a_flow_may_show_its_moves_without_naming_them():
    edit = copy.deepcopy(FINTA)
    edit["clips"][0]["text"] = "This is movimentos"
    for part in edit["clips"][1:]:
        del part["text"]
    (card,) = models.edit_cards(edit)
    assert card["text"] == "This is movimentos" and card["out"] == pytest.approx(10.6 + 3.5 + 2.7 - models.HOOK_GAP)
    assert models.problems(edit) == []


def test_a_later_hook_clip_may_carry_its_own_card():
    edit = copy.deepcopy(FINTA)  # the user: "when nego shows a bad move at the first ... a not like this text"
    edit["clips"].insert(
        1, {"src": "bronze/261218-finta/a.mov", "start": 14.0, "end": 16.0, "hook": True, "text": "Not like this"}
    )
    first, wrong = models.edit_cards(edit)[:2]
    assert wrong["text"] == "Not like this" and wrong["in"] == pytest.approx(10.6)
    assert first["out"] <= wrong["in"], "the title leaves before the wrong way is named"


def test_a_long_kicker_shrinks_to_fit():
    # bkavlak's name "descida basica troca negativa role": the kicker shrinks, short ones stay as they were
    long = cards.compose({"text": "Descida básica troca negativa rolê"}, 0)
    assert cards.KICKER_MIN <= long["kicker_size"] < cards.KICKER_SIZE
    assert cards.kicker_width(long) <= cards.SAFE_W
    assert cards.compose({"text": "Like this: queixada"}, 0)["kicker_size"] == cards.KICKER_SIZE
