"""Video types and edit files: what an edit may say, and what it means.

The fields are documented in the README. `load` is the one way to read an edit: it lists every
broken rule at once, so a typo from any collaborator fails before rendering. A new field goes
into the *_KEYS sets and `problems`, with a test.
"""

import json
import re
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
    "flow": "moves chained in one flow: the whole flow first at real speed under one card, then each "
    "move alone, in flow order, its card naming the move and popping on its peak",
}
STEP_IN, STEP_HIT, STEP_GAP = 0.1, 0.6, 0.35  # step card timing inside its step; hit lands on the finger count
PEAK_LEAD = 1.4  # an educational move cut starts this long before the move's peak (STYLE.md §8)
HOOK_HIT, HOOK_GAP = 0.5, 0.3  # educational hook card: lands by 0.5 s, gone as the hook ends
HOOK_SHRINK = 1.3  # then snaps small into its corner, so the hook move (and the face) stay clear
MAX_MOVE = 4.5  # a flow part is one move again, ~3 s; a step instead shows Touro's whole explanation
LANDING_HOLD = 0.7  # the last step keeps this long after its landing, so the video ends on a held stance
FUN_MAX = 2.5  # a closing fun moment (Touro or Nego playing to the camera): a last personal beat, not a scene
FUN_KEYS = {"src", "start", "end", "fun"}
FLOW_MAX = 30  # a flow video: the whole flow (~10 s) and each of its moves again (~3 s each)
GENERATED = ("educational", "flow")  # types whose cards come from the clips, not from hand-timed "cards"
PLACEHOLDER = re.compile(
    r"\b(move|unnamed)[ -]?\d+\b", re.IGNORECASE
)  # an index left where a name belongs  # just a cut: real speed, no card, no step facts

EDIT_KEYS = {
    "type",
    "clips",
    "output",
    "brightness",
    "shadows",
    "cards",
    "annotations",
}  # annotations: cut only kept footage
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


def outro_card(clip, start, end):
    """The closing move shows the name once more, and its kick knocks it away."""
    card = {"text": clip["text"], "in": start, "hit": start + HOOK_HIT, "out": end - HOOK_GAP}
    if "kick" in clip:
        card.update(kick=clip["kick"], out=start + clip["kick_at"])
    if card["out"] > start + HOOK_SHRINK + STEP_GAP:  # held long (no early kick): snap small like the hook
        card["shrink"] = start + HOOK_SHRINK
    return card


def later_hook_cards(clips, spans):
    """A hook clip after the first with its own "text" ("Not like this" over the wrong way) gets its own
    card that snaps small off the face like the first, and the first card leaves before it."""
    return [
        {"text": c["text"], "in": start, "hit": start + HOOK_HIT, "shrink": start + HOOK_SHRINK, "out": end - HOOK_GAP}
        for c, (start, end) in zip(clips, spans, strict=True)
        if "text" in c
    ]


def edit_cards(edit):
    """The edit's text cards: explicit "cards", or for educational edits one step card per step
    (a step = its intro + its move), opened by a hook card ("In <n> steps", or the hook clip's
    "text"). A move's peak is its step card's beat, so the number pops on the move."""
    if "cards" in edit:
        return edit["cards"]
    if edit["type"] not in GENERATED:
        return []
    spans = iter(timeline.segments(play_clips(edit)))
    hooks = hook_count(edit)
    steps = []
    if hooks:  # text from the very first frame: muted scrollers decide in ~1-3 s; one card spans all hook clips
        hook_spans = [next(spans) for _ in range(hooks)]
        later = later_hook_cards(edit["clips"][1:hooks], hook_spans[1:])
        hook, hook_end = edit["clips"][0], later[0]["in"] + HOOK_GAP if later else hook_spans[-1][1]
        card = {"text": hook.get("text", f"In {len(edit['clips']) - hooks} steps"), "in": 0.0, "hit": HOOK_HIT}
        card["out"] = hook_end - HOOK_GAP
        if "kick" in hook:  # the hook move knocks its card away at the impact (seconds into the clip)
            card.update(kick=hook["kick"], out=hook["kick_at"])
        if card["out"] > HOOK_SHRINK:  # a very short hook has no time to sit small
            card["shrink"] = HOOK_SHRINK
        steps += [card, *later]
    for n, clip in enumerate(body(edit["clips"])[hooks:], 1):  # the closing fun moment has no card
        start, end = next(spans)
        if clip.get("outro"):
            steps.append(outro_card(clip, start, end))
            continue
        if edit["type"] == "flow" and "text" not in clip:  # an unnamed part (movimentos): the flow card said it all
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
    if edit["type"] == "flow" and len(steps) == 1 and "kick" not in steps[0]:  # unnamed parts: no long text-free gap
        steps[0]["out"] = timeline.segments(play_clips(edit))[-1][1] - HOOK_GAP  # the small flow card stays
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
        require(clip.get("count") == n, f'step {n} needs "count": {n} (the fingers Touro shows): {clip}')
        require(clip.get("hand", "left") in ("left", "right"), f'hand is "left" or "right": {clip}')
    for clip, after in zip(steps, steps[1:], strict=False):  # a step shows the whole explanation, never the next count
        a, b = after.get("intro", (0, 0)) if after["src"] == clip["src"] else (0, 0)
        clear = clip.get("end", 0) <= a or clip.get("start", 0) >= b
        require(clear, f"step {clip.get('count')} runs into the next count, so split it: {clip}")
    moves = [c["move"] for c in clips if "move" in c]
    require(len(moves) == len(set(moves)), f"a move or gesture appears twice: {moves}")
    if steps:
        last = steps[-1]
        require(
            last.get("end", 0) - last.get("landing", float("inf")) >= LANDING_HOLD - 1e-9,
            f'the last step ends on a held landing: "landing" (source s) ≥ {LANDING_HOLD} s before "end": {last}',
        )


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
    require(kind in GENERATED or not any("kick" in c for c in clips), "hook kicks are for generated hook cards")
    for hook in (c for c in clips if c.get("hook")):
        if kind == "sequence":
            require(hook.get("speed", 1) < 1, "a sequence hook plays in slow motion (speed < 1)")
        if kind in GENERATED:
            require(hook.get("speed", 1) == 1, f"a {kind} hook plays at Touro's real speed (no speed change)")


def flow_problems(clips, require):
    """A flow video: the whole flow first (its moves back to back, the ginga between them
    cut), then each move of it alone. A part's card, if it has one, names its move or counts it ("Finta 1",
    "Finta 2"); without one (movimentos) the flow's own card covers it."""
    hooks = [c for c in clips if c.get("hook")]
    opening = bool(hooks) and clips[: len(hooks)] == hooks
    require(opening, "a flow opens with the whole flow: its hook clips first")
    parts = [c for c in clips if not (c.get("hook") or c.get("fun"))]
    require(2 <= len(parts) <= 4, f"a flow breaks down 2..4 moves, got {len(parts)}")
    for n, part in enumerate(parts, 1):
        require(not {"intro", "count", "hand", "outro"} & set(part), f"a flow part is one move, no steps: {part}")
        require(part.get("end", 0) - part.get("start", 0) <= MAX_MOVE, f"a flow part lasts ≤ {MAX_MOVE} s: {part}")
        text = part.get("text", part.get("move", ""))
        named = part.get("move", "").lower() in text.lower() or text.split()[-1:] == [str(n)]
        require(bool(part.get("move")) and named, f'a part\'s "text", if any, names its "move" or its number: {part}')
    moves = [c.get("move") for c in parts]
    require(len(moves) == len(set(moves)), f"a move appears twice: {moves}")
    if all("end" in c for c in clips):
        total = sum(span[1] - span[0] for span in timeline.segments(play_clips({"clips": clips})))
        require(total <= FLOW_MAX + FUN_MAX * any(c.get("fun") for c in clips), f"the flow runs {total:.1f} s")


def name_problems(edit, require):
    """A video is about its own named move: no "Move 9" card, no unnamed-N file, no other project's take."""
    texts = [c["text"] for c in edit.get("clips", []) if "text" in c] + [
        c.get("text", "") for c in edit.get("cards", [])
    ]
    for text in texts:
        require(not PLACEHOLDER.search(text), f"a card shows an index, not the move's name: {text!r}")
    output = edit.get("output", "")
    require(not PLACEHOLDER.search(output), f"name the move before making its video (ask the user): {output}")
    project = output.split("/")[1] if output.startswith("gold/") else None
    for src in (c.get("src", "") for c in edit.get("clips", [])):  # a split moves a take, and its edits must follow
        mine = not project or src.startswith(("$", f"bronze/{project}/"))
        require(mine, f"{src} is another project's footage: a {project} video shows only {project}")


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
    require(0 <= edit.get("shadows", 0) <= 0.15, "shadows lifts the darks gently: keep it within 0..0.15")
    for clip in edit.get("clips", []):
        require(not set(clip) - CLIP_KEYS, f"unknown clip keys {sorted(set(clip) - CLIP_KEYS)} in {clip}")
        require("src" in clip, f'clip without "src": {clip}')
        require(0.5 <= clip.get("speed", 1) <= 2, f"speed must be 0.5..2: {clip}")
        require(clip.get("start", 0) < clip.get("end", float("inf")), f"start must be before end: {clip}")
        if kind in GENERATED:
            require("start" in clip and "end" in clip, f"{kind} clips are explicit cuts (start, end): {clip}")
    clips = edit.get("clips", [])
    fun_problems(clips, require)
    hook_problems(kind, body(clips), require)
    if kind == "educational":
        step_problems(clips, require)
    if kind == "flow":
        flow_problems(clips, require)
    name_problems(edit, require)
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
    found = {f: problems(json.loads(f.read_text())) for f in data.records("gold/*/edits/*.json")}
    broken = {f: p for f, p in found.items() if p}
    for f, p in broken.items():
        print(f"{data.rel(f)}:\n- " + "\n- ".join(p))
    if broken:
        sys.exit(f"{len(broken)} of {len(found)} edit(s) break a rule")
    print(f"{len(found)} edit(s) follow the rules")
