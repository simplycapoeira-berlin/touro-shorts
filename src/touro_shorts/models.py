"""Video types and edit files: what an edit may say, and what it means.

The fields are documented in the README. `load` is the one way to read an edit: it lists every
broken rule at once, so a typo from any collaborator fails before rendering. A new field goes
into the *_KEYS sets and `problems`, with a test.
"""

import json
import sys

from . import annotations, cards, data, timeline

# Video types (STYLE.md §8). The key goes into every output's metadata; the description is the
# structure an edit of that type follows. A new kind of video is a new entry here.
MODELS = {
    "sequence": "one continuous movement sequence, opened by a slow-motion hook of its most "
    "spectacular move; hand-timed cards ride and get kicked by the movement",
    "educational": "opened by the most impressive move at real speed, then step by step: per "
    "technique the finger count, then the move; an automatic numbered step card "
    "lands on the fingers and pops on the move",
}
STEP_IN, STEP_HIT, STEP_GAP = 0.1, 0.6, 0.35  # step card timing inside its step; hit lands on the finger count
PEAK_LEAD = 1.4  # an educational move cut starts this long before the move's peak (STYLE.md §8)
HOOK_HIT, HOOK_GAP = 0.5, 0.3  # educational hook card: lands by 0.5 s, gone as the hook ends
HOOK_SHRINK = 1.3  # then snaps small into its corner, so the hook move (and the face) stay clear
MAX_MOVE = 4.5  # a step's move is ~2.7 s; a cut much longer likely runs into Touro's next count
LANDING_HOLD = 0.7  # the last step keeps this long after its landing, so the video ends on a held stance
MAX_SECONDS, FAIL_HOOK_EXTRA = 20, 7  # educational length; a hook of several clips (fails) may add up to 7 s
OUTRO_EXTRA = 3  # and a closing outro move up to 3 s
FUN_MAX = 2.5  # a closing fun moment (Touro or Nego playing to the camera): a last personal beat, not a scene
FUN_KEYS = {"src", "start", "end", "fun"}  # just a cut: real speed, no card, no step facts

EDIT_KEYS = {"type", "clips", "output", "brightness", "cards", "annotations"}  # annotations: cut only kept footage
CLIP_KEYS = {"src", "start", "end", "speed", "intro", "text", "hook", "kick", "kick_at"}
CLIP_KEYS |= {"move", "count", "landing", "hand", "outro"}  # what the footage shows, checked by `step_problems`
CLIP_KEYS |= {"fun"}  # the closing fun moment, checked by `fun_problems`
CARD_KEYS = {"text", "in", "hit", "out", "kick", "shrink", "beats", "side"}
PLAY_KEYS = ("src", "start", "end", "speed")


def hook_count(edit):
    """A video opens with its hook: the leading clips marked "hook": true (one move, or several
    fails followed by Touro's reaction)."""
    n = 0
    while n < len(edit["clips"]) and edit["clips"][n].get("hook", False):
        n += 1
    return n


def has_hook(edit):
    """Every video with several clips opens with a hook."""
    return hook_count(edit) > 0


def play_clips(edit):
    """Clips in play order. A clip's optional "intro" [start, end] (an educational step's finger
    count) is cut from the same source and plays right before the clip itself."""
    clips = []
    for clip in edit["clips"]:
        if "intro" in clip:
            clips.append({"src": clip["src"], "start": clip["intro"][0], "end": clip["intro"][1]})
        clips.append({k: clip[k] for k in PLAY_KEYS if k in clip})
    return clips


def edit_cards(edit):
    """The edit's text cards: explicit "cards", or for educational edits one step card per step
    (a step = its intro + its move), opened by a hook card ("In <n> steps", or the hook clip's
    "text"). A move's peak is its step card's beat, so the number pops on the move."""
    if "cards" in edit:
        return edit["cards"]
    if edit["type"] != "educational":
        return []
    spans = iter(timeline.segments(play_clips(edit)))
    hooks = hook_count(edit)
    steps = []
    if hooks:  # text from the very first frame: muted scrollers decide in ~1-3 s; one card spans all hook clips
        hook, hook_end = edit["clips"][0], [next(spans) for _ in range(hooks)][-1][1]
        card = {"text": hook.get("text", f"In {len(edit['clips']) - hooks} steps"), "in": 0.0, "hit": HOOK_HIT}
        card["out"] = hook_end - HOOK_GAP
        if "kick" in hook:  # the hook move knocks its card away at the impact (seconds into the clip)
            card.update(kick=hook["kick"], out=hook["kick_at"])
        if card["out"] > HOOK_SHRINK:  # a very short hook has no time to sit small
            card["shrink"] = HOOK_SHRINK
        steps.append(card)
    for n, clip in enumerate(body(edit["clips"])[hooks:], 1):  # the closing fun moment has no card
        start, end = next(spans)
        if clip.get("outro"):  # the closing move shows the name once more, and its kick knocks it away
            card = {"text": clip["text"], "in": start, "hit": start + HOOK_HIT, "out": end - HOOK_GAP}
            if "kick" in clip:
                card.update(kick=clip["kick"], out=start + clip["kick_at"])
            if card["out"] > start + HOOK_SHRINK + STEP_GAP:  # held long (no early kick): snap small like the hook
                card["shrink"] = start + HOOK_SHRINK
            steps.append(card)
            continue
        move_start = start
        if "intro" in clip:
            move_start, end = next(spans)
        card = {
            "text": clip.get("text", f"Step {n}"),
            "in": start + STEP_IN,
            "hit": start + STEP_HIT,
            "out": end - STEP_GAP,
            "beats": [min(move_start + PEAK_LEAD, end - STEP_GAP)],  # a step trimmed short beats as it leaves
        }
        if "hand" in clip:  # the card sits away from the raised hand, so it never covers the count
            card["side"] = "left" if clip["hand"] == "right" else "right"
        steps.append(card)
    return steps


def step_problems(clips, require):
    """The educational rules on what the footage shows: counts match, nothing repeats, the last
    step lands. These catch picking the wrong take, which the frames alone make easy to miss."""
    steps = [c for c in clips if not (c.get("hook") or c.get("outro") or c.get("fun"))]
    for n, clip in enumerate(steps, 1):
        intro = clip.get("intro", [0, 0.5])
        require(0.5 <= intro[1] - intro[0] <= 1.2, f"finger count (intro) should last 0.5..1.2 s: {clip}")
        apart = intro[1] <= clip.get("start", 0) or intro[0] >= clip.get("end", 0)  # the move may be a cleaner rep
        require(apart, f"finger count (intro) and the move must not overlap: {clip}")
        require(
            clip.get("end", 0) - clip.get("start", 0) <= MAX_MOVE,
            f"a step's move lasts ≤ {MAX_MOVE} s; a longer cut likely holds the next count, so split it: {clip}",
        )
        require(clip.get("count") == n, f'step {n} needs "count": {n} (the fingers Touro shows): {clip}')
        require(clip.get("hand", "left") in ("left", "right"), f'hand is "left" or "right": {clip}')
    moves = [c["move"] for c in clips if "move" in c]
    require(len(moves) == len(set(moves)), f"a move or gesture appears twice: {moves}")
    if steps:
        last = steps[-1]
        require(
            last.get("end", 0) - last.get("landing", float("inf")) >= LANDING_HOLD - 1e-9,
            f'the last step ends on a held landing: "landing" (source s) ≥ {LANDING_HOLD} s before "end": {last}',
        )
    if all("end" in c for c in clips):
        hooks = sum(1 for c in clips if c.get("hook"))
        limit = MAX_SECONDS + FAIL_HOOK_EXTRA * (hooks > 1) + OUTRO_EXTRA * any(c.get("outro") for c in clips)
        limit += FUN_MAX * any(c.get("fun") for c in clips)
        total = sum(span[1] - span[0] for span in timeline.segments(play_clips({"clips": clips})))
        require(total <= limit, f"the video runs {total:.1f} s, over {limit:g} s")


def hook_problems(kind, clips, require):
    """A video opens with its hook clips, played as the type wants them."""
    if len(clips) > 1:
        require(clips[0].get("hook", False), 'a video with several clips opens with a hook (first clip "hook": true)')
    marks = [c.get("hook", False) for c in clips]
    require(marks == sorted(marks, reverse=True), "hook clips come first, before every step")
    kickers = [c for c in clips[1:] if not c.get("outro")]
    require(not any("kick" in c or "kick_at" in c for c in kickers), "only the first hook clip or the outro can kick")
    outros = [c.get("outro", False) for c in clips]
    require(outros == sorted(outros) and sum(outros) <= 1, "one outro at most, and it is the last clip")
    require(all("text" in c for c in clips if c.get("outro")), 'an outro shows a card: give it "text"')
    hook_only = kind == "educational" and all(c.get("hook") for c in clips)  # the `hook` format: no steps
    require(not hook_only or "text" in clips[0], 'a hook-only video names its move: give the hook "text"')
    require(all(("kick" in c) == ("kick_at" in c) for c in clips), 'a hook kick needs "kick" and "kick_at"')
    require(kind == "educational" or not any("kick" in c for c in clips), "hook kicks are for generated hook cards")
    for hook in (c for c in clips if c.get("hook")):
        if kind == "sequence":
            require(hook.get("speed", 1) < 1, "a sequence hook plays in slow motion (speed < 1)")
        if kind == "educational":
            require(hook.get("speed", 1) == 1, "an educational hook plays at Touro's real speed (no speed change)")


def body(clips):
    """The clips before the closing fun moment, if there is one: the hook, steps and outro."""
    return clips[:-1] if clips and clips[-1].get("fun") else clips


def fun_problems(clips, require):
    """At most one fun moment, and it closes the video: a short cut of real footage."""
    funs = [c for c in clips if c.get("fun")]
    require(len(funs) <= 1 and body(clips) == clips[: len(clips) - len(funs)], "one fun moment at most, last")
    for clip in funs:
        require(set(clip) <= FUN_KEYS, f"a fun moment is a plain cut (src, start, end): no speed, card or kick: {clip}")
        length = clip.get("end", float("inf")) - clip.get("start", 0)
        require(length <= FUN_MAX, f"a fun moment lasts at most {FUN_MAX} s (start, end): {clip}")


def problems(edit):
    """Every rule the edit breaks, as readable messages. Empty means it can be rendered."""
    found = []

    def require(ok, message):
        if not ok:
            found.append(message)

    kind = edit.get("type")
    require(kind in MODELS, f'"type" must be one of {sorted(MODELS)}, got {kind!r}')
    require(
        not set(edit) - EDIT_KEYS, f"unknown edit keys {sorted(set(edit) - EDIT_KEYS)} (allowed: {sorted(EDIT_KEYS)})"
    )
    require("clips" in edit and "output" in edit, 'an edit needs "clips" and "output"')
    require(-0.2 <= edit.get("brightness", 0) <= 0.2, "brightness is a subtle grade: keep it within -0.2..0.2")
    for clip in edit.get("clips", []):
        require(not set(clip) - CLIP_KEYS, f"unknown clip keys {sorted(set(clip) - CLIP_KEYS)} in {clip}")
        require("src" in clip, f'clip without "src": {clip}')
        require(0.5 <= clip.get("speed", 1) <= 2, f"speed must be 0.5..2: {clip}")
        require(clip.get("start", 0) < clip.get("end", float("inf")), f"start must be before end: {clip}")
        if kind == "educational":
            require("start" in clip and "end" in clip, f"educational steps are explicit cuts (start, end): {clip}")
    clips = edit.get("clips", [])
    fun_problems(clips, require)
    hook_problems(kind, body(clips), require)
    if kind == "educational":
        step_problems(clips, require)
    if found:
        return found  # card checks below assume a well-formed edit
    if "annotations" in edit:
        data = annotations.load(edit["annotations"])
        found += annotations.cut_problems(play_clips(edit), data)
        if kind == "educational":
            found += annotations.count_problems([c for c in clips if not c.get("hook") and not c.get("outro")], data)

    for index, card in enumerate(edit_cards(edit)):
        require(not set(card) - CARD_KEYS, f"unknown card keys {sorted(set(card) - CARD_KEYS)} in {card}")
        words = card.get("text", "").split()
        require(2 <= len(words) <= 6, f"a card has 2..6 words (kicker + key word): {card}")
        require(card.get("in", 0) < card.get("hit", -1) < card.get("out", -1), f"in < hit < out: {card}")
        require(
            card.get("hit", 0) - card.get("in", 0) <= 0.8,
            f"key word lands too late for short attention (hit - in <= 0.8): {card}",
        )
        require(card.get("kick") in (None, "left", "right"), f'kick is "left" or "right": {card}')
        require(
            "shrink" not in card or card.get("hit", 0) < card["shrink"] < card.get("out", 0),
            f"shrink must fall between hit and out: {card}",
        )
        beats = card.get("beats", [])
        require(
            beats == sorted(beats) and all(card.get("hit", 0) < b <= card.get("out", 0) for b in beats),
            f"beats are move moments in order, between hit and out: {card}",
        )
        if len(words) >= 2:
            require(
                cards.kicker_width(cards.compose(card, index)) <= cards.SAFE_W,
                f"kicker wider than the safe width: {card}",
            )
    return found


def load(edit_path):
    """Read an edit file; exit listing every broken rule instead of rendering a broken edit."""
    edit = json.loads(timeline.source(edit_path).read_text())
    found = problems(edit)
    if found:
        sys.exit(f"{edit_path} breaks {len(found)} rule(s):\n- " + "\n- ".join(found))
    return edit


def check():
    """Every edit in the store against the rules, as CI once checked the committed ones."""
    edits = [f for f in sorted(data.path("gold").glob("*/edits/*.json")) if f.name != "manifest.json"]
    found = {f: problems(json.loads(f.read_text())) for f in edits}
    broken = {f: p for f, p in found.items() if p}
    for f, p in broken.items():
        print(f"{data.rel(f)}:\n- " + "\n- ".join(p))
    if broken:
        sys.exit(f"{len(broken)} of {len(found)} edit(s) break a rule")
    print(f"{len(found)} edit(s) follow the rules")
