"""The app's features, as simulated users live them: tests/features/*.feature, in Gherkin, run in a real
browser (Playwright) against the studio server and the mock world of app_world.py.

Chromium comes from `uv run playwright install chromium`, or from $PLAYWRIGHT_CHROMIUM when a matching
build is already on this computer."""

import json
import os
import re
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import Page, expect, sync_playwright
from pytest_bdd import given, parsers, scenarios, then, when

from app_world import Desktop, clip, files, jpeg, shoot
from touro_shorts import annotations, layers, review, store, studio

scenarios("features")
FAKE_CLAUDE = (Path(__file__).parent / "fake_claude.js").read_text()
VIDEO = re.compile(r"\.(mp4|mov|m4v)$", re.I)
names = parsers.parse  # every step names what it acts on in quotes


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as run:
        chromium = run.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM") or None)
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1400, "height": 900})
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    context.set_default_timeout(8000)
    opened = context.new_page()
    opened.asked = []  # every request the page made to the studio server, for the load scenarios
    opened.on("request", lambda r: opened.asked.append(r.url.split("/", 3)[-1]))
    yield opened
    context.close()


@pytest.fixture
def world(browser, tmp_path, monkeypatch, tmp_path_factory):
    assert browser.is_connected()  # launched first: Playwright finds its browsers under the real HOME
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # nothing of this computer's own folders is seen
    (tmp_path / "home").mkdir()
    return SimpleNamespace(
        root=tmp_path,
        env=monkeypatch,
        videos=[],
        install=None,
        cache=tmp_path_factory.getbasetemp(),
    )


@pytest.fixture
def url(world):
    server = ThreadingHTTPServer(("127.0.0.1", 0), studio.handler())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def eventually(check, seconds=8.0):
    """Wait for something the page does in the background (a step, a save) to be true."""
    end = time.time() + seconds
    while not (ok := check()) and time.time() < end:
        time.sleep(0.1)
    return ok


def settled(page: Page):
    """The page has finished the step it started: its status no longer says what it is doing."""
    page.wait_for_function("() => !document.querySelector('#status').textContent.endsWith('…')")
    page.wait_for_timeout(300)  # then it reloads the state and draws it again


def captions(page: Page, scope="#work"):
    """The file names of the tiles shown, in order."""
    return page.eval_on_selector_all(f"{scope} figure figcaption", "els => els.map((e) => e.firstChild.textContent)")


def listed(text):
    return [t.strip() for t in text.split(",") if t.strip()]


# Given: the world


@given("the mock shoot is on this computer")
def mock_shoot(world):
    world.data = world.drive = shoot(world.root, clip(world.cache))
    world.shoot = world.data / "silver/annotations/261218.json"
    world.tags = world.root / "tags.json"  # the repository's tag list, copied: a test never changes the real one
    world.tags.write_text(annotations.TAGS.read_text())
    world.env.setattr(annotations, "TAGS", world.tags)
    world.env.setenv("TOURO_DATA", str(world.data))
    world.reviews = []
    world.env.setattr(studio.review, "serve", world.reviews.append)  # no browser opens from a test


@given(names('"{project}" has the edit of its hook'))
def hook_edit(world, project):
    hook = {"src": f"bronze/{project}/IMG_9002.MOV", "start": 0.1, "end": 0.9, "text": "Like this: armada"}
    hook |= {"hook": True, "kick": "left", "kick_at": 0.6}
    edit = {"type": "educational", "clips": [hook], "output": f"gold/{project}/armada-hook.mp4"}
    path = world.data / f"gold/{project}/edits/261218-armada-hook.json"
    path.parent.mkdir()
    path.write_text(json.dumps(edit))


@given(parsers.parse("{n:d} more projects with {k:d} versions and covers each"))
def big_shoot(world, n, k):
    video = clip(world.cache)
    for i in range(n):
        out = world.data / f"gold/2612{i:02d}-move-{i}"
        out.mkdir(parents=True)
        for v in range(1, k + 1):
            (out / f"move-{i}-hook-v{v}.mp4").write_bytes(video + bytes(v))
            (out / f"move-{i}-hook-cover-v{v}.jpg").write_bytes(jpeg())


@given("the touro-shorts folder on this computer is older than the app")
def older_backend(world):
    """What `state` said before silver, jobs and the store existed (PR 31): no segments, silver, jobs or
    drive, and the phone's clips apart from the inbox."""
    newer = studio.state

    def state():
        found = newer()
        for p in found["projects"]:
            del p["segments"], p["silver"]
        return {**{k: v for k, v in found.items() if k not in ("jobs", "drive")}, "phone": []}

    world.env.setattr(studio, "state", state)


@given(parsers.parse("the inbox holds {n:d} clip(s)"))
def inbox_holds(world, n):
    inbox = world.data / "bronze/inbox"
    for old in inbox.glob("*"):
        old.unlink()
    for i in range(n):
        (inbox / f"IMG_95{i:02d}.MOV").write_bytes(b"clip")


@given("this computer has no store yet")
def no_store(world):
    world.env.delenv("TOURO_DATA")
    world.env.setattr(store, "LOCAL", world.root / "store.local")


@given(names('Google Drive knows "{name}" as "{found}"'))
def drive_knows(world, name, found):
    """Drive for desktop has uploaded that one file of gold and marked its id (layers.drive_id)."""
    world.env.setattr(layers, "drive_id", lambda path: found if path.name == name else None)


@when(names('"{path}" appears in the store'))
def appears(world, path):
    """Made by Claude, a step, or another account's work synced in by Drive: not by this page."""
    (world.data / path).parent.mkdir(parents=True, exist_ok=True)
    (world.data / path).write_bytes(clip(world.cache) + b"\0\0")


@when(parsers.parse("Drive syncs {n:d} clips into the inbox, one every {seconds:f} seconds"))
def drive_syncs(page, world, n, seconds):
    page.asked.clear()
    for i in range(n):
        (world.data / f"bronze/inbox/IMG_96{i:02d}.MOV").write_bytes(b"clip")
        time.sleep(seconds)
    page.wait_for_timeout(3500)  # the last one shows too


@then(parsers.parse("the page read the store at most {n:d} times"))
def store_reads(page, n):
    reads = [a for a in page.asked if a == "state"]
    assert len(reads) <= n, len(reads)


@then(parsers.parse("the page asked for at most {n:d} files"))
def files_asked(page, n):
    asked = [a for a in page.asked if a.startswith("file/")]
    assert len(asked) <= n, len(asked)


@when(names('they play "{name}"'))
def play(page, name):
    video = page.locator("#work figure", has=page.locator("figcaption", has_text=name)).locator("video")
    video.evaluate("v => { v.muted = true; return v.play(); }")


@then(names('the work area lists "{names_}"'))
def work_lists(page, names_):
    assert eventually(lambda: set(listed(names_)) <= set(captions(page))), captions(page)


@given("the Share list holds these videos")
def share_list(world, datatable):
    head, *rows = datatable
    for row in rows:
        video = {k: v for k, v in zip(head, row, strict=True) if v and k != "id"}
        video["views"] = int(video.get("views", 0))
        world.videos.append({"id": row[0], "data": video})


# Given: who opens the app, and where


def open_app(page: Page, url, world, desktop=None, path=""):
    if desktop is not None or world.videos or world.install:
        seed = {
            "videos": world.videos,
            "desktop": desktop is not None,
            "install": world.install,
        }
        page.add_init_script(f"window.__seed = {json.dumps(seed)};\n{FAKE_CLAUDE}")
    page.goto(url + path)


@given("an editor opens the studio")
@when("an editor opens the studio")
def editor_opens(page, url, world):
    page.goto(url)
    expect(page.locator("#tabs a")).to_have_count(5)
    settled(page)
    world.page = page


@when("a friend opens the shared link")
def friend_opens(page, url, world):
    open_app(page, url, world, path="/wall.html")  # the wall's own artifact: no computer, shareable
    expect(page.locator(".wall .card").first).to_be_visible()
    world.page = page


@when("someone opens the app's link in a browser")
def browser_opens(page, url, world):
    open_app(page, url, world)
    expect(page.locator(".wall .card").first).to_be_visible()
    world.page = page


@given("an editor opens the desktop app")
@when("an editor opens the desktop app")
def desktop_opens(page, url, world):
    repo = world.root / "home/Documents/touro-shorts"
    (repo / "src/touro_shorts").mkdir(parents=True)
    (repo / "src/touro_shorts/studio.py").write_text("")
    (world.root / "home/Library/touro-shorts").mkdir(parents=True)  # media libraries are never searched
    Desktop(world.root / "home").expose(page)
    open_app(page, url, world, desktop=True)
    expect(page.locator("#tabs a")).to_have_count(5)
    settled(page)
    world.page = page


# When: what they do


@given(names('they open the "{tab}" tab'))
@when(names('they open the "{tab}" tab'))
def open_tab(page, tab):
    page.locator("#tabs a", has_text=tab).click()
    expect(page.locator("body")).to_have_attribute("data-page", tab.lower())


@when(names('they open the project "{name}"'))
def open_project(page, name):
    page.locator("#tabs a", has_text="Clips").click()
    page.locator("#nav a", has_text=name).click()
    expect(page.locator("#work h2").first).to_contain_text(name)


@when("they go back")
def go_back(page):
    page.go_back()


@when(names('they go to the address "{address}"'))
def go_to(page, address):
    page.evaluate("(h) => { location.hash = h; }", address)
    page.wait_for_timeout(200)


@when(names('they pick the "{theme}" theme'))
def pick_theme(page, theme):
    page.locator("#theme button", has_text=theme).click()


@when("they reload the page")
def reload(page):
    page.reload()
    expect(page.locator("#tabs a")).to_have_count(5)


@when(names('they drop the files "{files}" on the page'))
def drop(page, files):
    page.evaluate(
        """(names) => {
          const dataTransfer = new DataTransfer();
          for (const name of names) dataTransfer.items.add(new File(["clip"], name, { type: "video/quicktime" }));
          window.dispatchEvent(new DragEvent("drop", { dataTransfer, bubbles: true, cancelable: true }));
        }""",
        listed(files),
    )
    page.wait_for_function("() => !document.querySelector('#status').textContent.startsWith('Uploading')")


@when(names('they press "{label}"'))
def press(page, label):
    page.get_by_role("button", name=label, exact=True).first.click()
    settled(page)


@when(names('they double-click "{label}"'))
def double_click(page, label):
    page.get_by_role("button", name=label, exact=True).first.dblclick()
    settled(page)
    page.wait_for_timeout(1500)  # the second press's step too


@when(names('they start "{label}"'))
def start(page, label):
    page.get_by_role("button", name=label, exact=True).click()  # it keeps running: nothing to wait for


@when(names('they press "{label}" on "{name}"'))
def press_on(page, label, name):
    page.locator("#work figure", has_text=name).get_by_role("button", name=label, exact=True).click()
    settled(page)


@when(parsers.parse('they set segment {n:d} to {start} to {end} as "{verdict}"'))
def set_segment(page, n, start, end, verdict):
    type_segment(page, n, start, end, verdict)
    page.locator("figure.segment").nth(n - 1).get_by_role("button", name="Save").click()
    settled(page)


@when(parsers.parse('they type segment {n:d} as {start} to {end} and "{verdict}"'))
def type_segment(page, n, start, end, verdict):
    seg = page.locator("figure.segment").nth(n - 1)
    for i, value in enumerate((start, end)):
        seg.get_by_role("spinbutton").nth(i).fill(value)
        seg.get_by_role("spinbutton").nth(i).dispatch_event("change")
    seg.get_by_role("button", name=verdict.capitalize(), exact=True).click()


@when(parsers.parse('they move the {edge} of segment {n:d} by {k:d} step(s) with the "{key}" key'))
def nudge_segment(page, edge, n, k, key):
    handle = page.locator("figure.segment").nth(n - 1).get_by_role("slider", name=f"{edge.capitalize()} of the segment")
    handle.focus()
    for _ in range(k):
        handle.press(key)


@when(parsers.parse("they drag the end of segment {n:d} to the left"))
def drag_segment(page, n):
    segment = page.locator("figure.segment").nth(n - 1)
    # the timeline takes the clip's length once its video loads: until then the handle still moves
    assert eventually(lambda: segment.locator("video").evaluate("v => v.readyState > 0"))
    handle = segment.get_by_role("slider", name="End of the segment")
    box = handle.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] - 40, box["y"] + box["height"] / 2, steps=5)
    page.mouse.up()


@given(names('Claude flagged segment {n:d} "{flag}", rated it {score:d} and noted "{note}"'))
def flagged(world, n, flag, score, note):
    found = json.loads(world.shoot.read_text())
    found["segments"][n - 1] |= {"flags": [flag], "estimate": score, "note": note, "suggest": "reject"}
    world.shoot.write_text(json.dumps(found))


@given(parsers.parse("the shoot has a segment of {start:f} to {end:f} that nobody reviewed"))
def unreviewed(world, start, end):
    found = json.loads(world.shoot.read_text())
    found["segments"].append({**found["segments"][0], "start": start, "end": end, "verdict": None})
    world.shoot.write_text(json.dumps(found))


@when(parsers.parse("Claude changes segment {n:d} to {start:f} to {end:f} meanwhile"))
def changed_meanwhile(world, n, start, end):
    found = json.loads(world.shoot.read_text())
    found["segments"][n - 1] |= {"start": start, "end": end}
    world.shoot.write_text(json.dumps(found))


@when(parsers.parse('they label segment {n:d} "{label}"'))
def label_segment(page, n, label):
    page.locator("figure.segment").nth(n - 1).get_by_label("What it shows").select_option(label=label)
    settled(page)


@when(parsers.parse('they tag segment {n:d} "{tag}"'))
def tag_segment(page, n, tag):
    seg = page.locator("figure.segment").nth(n - 1)
    seg.get_by_label("New tag").fill(tag)
    seg.get_by_label("New tag").press("Enter")
    settled(page)


@then(parsers.re(r'segment (?P<n>\d+) is tagged "(?P<tags>[^"]*)"'))
def segment_tagged(page, n, tags):
    expect(page.locator("figure.segment").nth(int(n) - 1).locator(".tagger .tag")).to_have_count(len(listed(tags)))
    shown = page.locator("figure.segment").nth(int(n) - 1).locator(".tagger .tag").all_inner_texts()
    assert [t.split("\n")[0].rstrip("×").strip() for t in shown] == [f"#{t}" for t in listed(tags)], shown


@then(parsers.parse('segment {n:d} offers the tags "{tags}"'))
def offered(page, n, tags):
    found = (
        page.locator("figure.segment")
        .nth(n - 1)
        .locator("datalist option")
        .evaluate_all("os => os.map((o) => o.value)")
    )
    assert found == listed(tags), found


@then(parsers.parse('the tag list holds "{tag}"'))
def tag_listed(world, tag):
    assert tag in [t["tag"] for t in json.loads(world.tags.read_text())]


@then(parsers.re(r'the shoot holds segment (?P<n>\d+) labelled "(?P<label>[^"]*)" with the tags "(?P<tags>[^"]*)"'))
def shoot_tags(world, n, label, tags):
    seg = json.loads(world.shoot.read_text())["segments"][int(n) - 1]
    assert (seg.get("label"), seg.get("tags", [])) == (label, listed(tags)), seg


@then(parsers.parse('segment {n:d} is "{state}"'))
def segment_is(page, n, state):
    expect(page.locator("figure.segment").nth(n - 1).locator(".effect")).to_have_text(state)


@then(parsers.parse('segment {n:d} reports "{text}"'))
def segment_reports(page, n, text):
    expect(page.locator("figure.segment").nth(n - 1).locator(".result")).to_contain_text(text)


@then(parsers.parse('segment {n:d} shows the annotations "{chips}"'))
def segment_annotations(page, n, chips):
    shown = page.locator("figure.segment").nth(n - 1).locator(".notes li").all_inner_texts()
    assert all(c in shown for c in listed(chips)), shown


@then(parsers.parse("segment {n:d} runs from {start} to {end}"))
def segment_runs(page, n, start, end):
    boxes = page.locator("figure.segment").nth(n - 1).get_by_role("spinbutton")
    expect(boxes.nth(0)).to_have_value(start)
    expect(boxes.nth(1)).to_have_value(end)


@then(parsers.parse('the Save of segment {n:d} says "{label}" and is disabled'))
def save_disabled(page, n, label):
    save = page.locator("figure.segment").nth(n - 1).locator("button.save")
    expect(save).to_have_text(label)
    expect(save).to_be_disabled()


@then(parsers.parse('the shoot holds segment {n:d} as {start:f} to {end:f} "{verdict}"'))
def shoot_holds(world, n, start, end, verdict):
    seg = json.loads(world.shoot.read_text())["segments"][n - 1]
    assert (seg["start"], seg["end"], seg["verdict"]) == (start, end, verdict), seg


@when(parsers.parse("they wait {seconds:f} seconds"))
def wait(page, seconds):
    page.wait_for_timeout(seconds * 1000)


@when(names('they press the suggestion "{chip}"'))
def suggestion(page, chip):
    page.locator("#asks button", has_text=chip).click()


@when(names('they filter by "{chip}"'))
def filter_by(page, chip):
    page.locator(".bar .chip", has_text=re.compile(rf"^{chip}\d")).click()


@when(names('they search for "{words}"'))
def search(page, words):
    page.locator("#q").press_sequentially(words, delay=30)  # typed, as a person types


def card(page: Page, title):
    return page.locator(".wall .card").filter(has=page.locator("h3", has_text=re.compile(f"^{re.escape(title)}$")))


@when(names('they press "{label}" on the card "{title}"'))
def press_on_card(page, label, title):
    card(page, title).get_by_role("button", name=label).click()


@then(names('the page links "{label}" to the wall'))
def links_wall(page, label):
    expect(page.get_by_role("link", name=label)).to_have_attribute("href", re.compile(r"^https://claude\.ai/artifact/"))


@when(names('they press Mark published on "{title}"'))
def mark_published(page, title):
    card(page, title).get_by_role("button", name="Mark published").click()


def edit_video(page: Page, title, field, value):
    card(page, title).locator("h3").click()
    box = page.locator("dialog").locator(f"[name={field}]")
    box.select_option(label=value) if field == "status" else box.fill(value)
    page.locator("dialog").get_by_role("button", name="Save").click()


@when(names('they set the views to {n} on "{title}"'))
def set_views(page, n, title):
    edit_video(page, title, "views", n)


@when(names('they set the status to {label} on "{title}"'))
def set_status(page, label, title):
    edit_video(page, title, "status", label)


@when("they pick the store's folder")
def pick_store(page, world):
    page.locator("section.drive input").fill(str(world.drive))
    page.get_by_role("button", name="Use this folder").click()
    settled(page)


@when(names('they press the "{key}" key on the frame slider'))
def slide(page, key):
    page.get_by_label("Frame", exact=True).press(key)


@when(names('they pick the other footage "{clip_}"'))
def other_footage(page, clip_):
    page.get_by_label("Other footage").select_option(label=clip_)


# Then: what they see


@then(names('the frame picker shows "{text}"'))
def picker_shows(page, text):
    expect(page.locator("dialog.cover .time")).to_have_text(text)
    at = float(text.split(" · ")[1].removesuffix(" s"))  # and the video is really there, inside that frame
    on_screen = lambda: page.locator("dialog.cover video").evaluate("v => v.currentTime")  # noqa: E731
    assert eventually(lambda: abs(on_screen() - at - 0.5 / 30) < 0.01), on_screen()


@then(names('the frame picker says "{text}"'))
def picker_says(page, text):
    expect(page.locator("dialog.cover")).to_contain_text(text, timeout=30000)


@then(names('the newest cover of "{project}" was made from "{src}" at "{at}"'))
def cover_made(world, project, src, at):
    job = studio.state()["jobs"][0]
    edit = f"gold/{project}/edits/261218-armada-hook.json"
    assert (job["job"], job["args"], job["status"]) == ("thumbnail", [edit, at, src], "done")
    assert (world.data / f"gold/{project}/armada-hook-cover-v2.jpg").is_file()


@then(names('the page is "{name}"'))
def page_is(page, name):
    expect(page.locator("body")).to_have_attribute("data-page", name)


MARKS = {  # what only that stage's work area says
    "ingest": "Bring a shoot into projects",
    "clips": "2 project(s)",
    "edits": "Every version of every edit",
    "share": "Every short, ready to share",
    "jobs": "What ran, and how it ended",
}


@then(names('the work area shows the "{stage}" stage'))
def shows_stage(page, stage):
    expect(page.locator("#work")).to_contain_text(MARKS[stage])
    for other, mark in MARKS.items():
        if other != stage:
            expect(page.locator("#work")).not_to_contain_text(mark)


@then(names('the "{tab}" tab is the current one'))
def current_tab(page, tab):
    expect(page.locator("#tabs a[aria-current=true]")).to_contain_text(tab)


@then(names('the heading says "{text}"'))
def heading(page, text):
    expect(page.locator("#work h2").first).to_have_text(text)


@then(names('the address is "{address}"'))
def address(page, address):
    assert eventually(lambda: page.evaluate("location.hash") == address), page.evaluate("location.hash")


@then(names('the "{theme}" theme is pressed'))
def theme_pressed(page, theme):
    expect(page.locator("#theme button[aria-pressed=true]")).to_have_text(theme)


@then(names('the Projectify button says "{text}"'))
def projectify_button(page, text):
    expect(page.locator("#work button.big").first).to_have_text(text)


@then(names('the inbox shows "{files}"'))
def inbox_shows(page, files):
    page.locator("#tabs a", has_text="Ingest").click()
    assert eventually(lambda: sorted(captions(page)) == sorted(listed(files))), captions(page)


@given(names('the Claude desktop app says the editor is "{state}", and installing answers "{answer}"'))
def install_states(world, state, answer):
    world.install = {"state": state, "request": answer}


@given("the Claude desktop app can open the installed editor")
def can_open(world):
    world.install["open"] = True


@then(names('the page asked to "{calls}"'))
def install_asked(page, calls):
    expect(page.locator("#status")).not_to_be_empty()
    assert page.evaluate("window.__install") == listed(calls)


@then(names('the status says "{text}"'))
def status_says(page, text):
    expect(page.locator("#status")).to_have_text(text)


@then(names('the error says "{text}"'))
def error_says(page, text):
    expect(page.locator("#problems .problem")).to_contain_text(text)


@then("no error is shown")
def no_error(page):
    expect(page.locator("#problems .problem")).to_have_count(0)


@given(names('the clip "{path}" is not on this computer'))
def clip_gone(world, path):
    (world.root / "store" / path).unlink()


@when(parsers.parse('they press "{label}" on segment {n:d}'))
def press_on_segment(page, label, n):
    page.locator("figure.segment").nth(n - 1).get_by_role("button", name=label, exact=True).click()


@then(parsers.parse("segment {n:d} plays in place"))
def segment_plays(page, n):
    expect(page.locator("figure.segment").nth(n - 1).locator("video[src^='blob:']")).to_have_count(1, timeout=20000)


@then(parsers.parse('segment {n:d} says "{text}"'))
def segment_says(page, n, text):
    expect(page.locator("figure.segment").nth(n - 1).locator(".problem")).to_contain_text(text)


@then(parsers.parse('segment {n:d} offers "{label}"'))
def segment_offers(page, n, label):
    expect(
        page.locator("figure.segment").nth(n - 1).locator(".problem").get_by_role("button", name=label, exact=True)
    ).to_have_count(1)


@then(names('the store holds a preview of "{stem}"'))
def preview_made(world, stem):
    assert list((world.root / "store" / review.PREVIEWS).glob(f"{stem}-*.mp4"))


@then(names('the Store card says "{text}"'))
def drive_card(page, text):
    expect(page.locator("section.drive h3")).to_have_text(text)


@then("the Store card names the store")
def store_named(page, world):
    expect(page.locator("section.drive h3")).to_have_text(f"…/{world.drive.parent.name}/store")


@then(names('the project card "{name}" says "{text}"'))
def project_card(page, name, text):
    expect(page.locator("a.card", has_text=name).locator("small").last).to_have_text(text)


@then(parsers.re(r'the (?P<layer>\w+) layer holds "(?P<paths>[^"]*)"'))
def layer_holds(world, layer, paths):
    folder = world.drive / layer
    want = {p for p in files(folder) if p.split("/")[0] in store.SHARED} | set(listed(paths))
    assert eventually(lambda: files(folder) == want), files(folder)


@then(names('the versions of "{project}" are "{renders}"'))
def versions_are(page, project, renders):
    scope = f"section.pick:has(h2 a[href='#edits-{project}'])"
    shown = lambda: [n for n in captions(page, scope) if VIDEO.search(n)]  # noqa: E731
    assert eventually(lambda: shown() == listed(renders)), shown()


@then(names('"{name}" is tagged "{tag}"'))
def tagged(page, name, tag):
    expect(page.locator("#work figure", has_text=name).locator(".tag")).to_have_text(tag)


@then(names('"{name}" is not tagged "{tag}"'))
def not_tagged(page, name, tag):
    expect(page.locator("#work figure", has_text=name).locator(".tag", has_text=tag)).to_have_count(0)


@then(names('"{name}" is marked as a {kind}'))
def marked(page, name, kind):
    expect(page.locator("#work figure", has_text=name).locator(".kind")).to_have_text(kind)


@then(names('the card "{title}" downloads "{file}"'))
def downloads(page, title, file):
    """Saved through claude.ai's downloads: a link can't download from claude.ai's frame (not on an iPhone)."""
    downloaded(page, card(page, title), file)


def downloaded(page, entry, file):
    entry.get_by_role("button", name="Download").click()
    saved = lambda: page.evaluate("() => window.__saved || []")  # noqa: E731
    assert eventually(lambda: saved() == [file]), saved()


def item(page: Page, title):
    """One video or thumbnail in a project's pop-up on the friends' wall."""
    return page.locator("dialog.project .item").filter(has=page.get_by_role("heading", name=title, exact=True))


@when(names('they open the card "{title}"'))
def open_project_popup(page, title):
    card(page, title).click()
    expect(page.locator("dialog.project")).to_be_visible()


@when(names('they press "{label}" in the pop-up'))
def press_in_popup(page, label):
    page.locator("dialog.project").get_by_role("button", name=label).click()


@then("the pop-up is gone")
def popup_gone(page):
    expect(page.locator("dialog")).to_have_count(0)


@then(parsers.parse("the pop-up shows {videos:d} videos and {thumbnails:d} thumbnail(s)"))
def popup_shows(page, videos, thumbnails):
    parts = page.locator("dialog.project section")
    expect(parts.filter(has_text="Videos").locator(".item")).to_have_count(videos)
    expect(parts.filter(has_text="Thumbnails").locator(".item")).to_have_count(thumbnails)


@then(names('the pop-up says "{text}"'))
def popup_says(page, text):
    expect(page.locator("dialog.project")).to_contain_text(text)


@then(names('in the pop-up "{one}" and "{other}" are side by side'))
def popup_side_by_side(page, one, other):
    a, b = item(page, one).bounding_box(), item(page, other).bounding_box()
    assert a["y"] == b["y"] and a["x"] + a["width"] <= b["x"], (a, b)


@then(names('in the pop-up "{title}" links "{label}" to "{href}"'))
def popup_links(page, title, label, href):
    expect(item(page, title).get_by_role("link", name=label)).to_have_attribute("href", href)


@then(names('in the pop-up "{title}" downloads "{file}"'))
def popup_downloads(page, title, file):
    downloaded(page, item(page, title), file)


@then(names('"{name}" shows the button "{label}"'))
def shows_button(page, name, label):
    expect(page.locator("#work figure", has_text=name).get_by_role("button", name=label, exact=True)).to_be_visible()


@then(names('the page shows "{text}"'))
def page_shows(page, text):
    expect(page.locator("#work")).to_contain_text(text)


@then(names('the newest job is "{job}" for "{args}" and "{status}"'))
def newest_job(page, job, args, status):
    row = page.locator("table.jobs tr").nth(1).locator("td")
    expect(row.nth(1)).to_have_text(job)
    expect(row.nth(2)).to_have_text(args)
    expect(row.nth(4)).to_have_text(status)


@then("there are no stage tabs")
def no_tabs(page):
    expect(page.locator("#tabs a")).to_have_count(0)
    expect(page.locator("#nav a")).to_have_count(0)


@then(names('the wall shows "{titles}"'))
def wall_shows(page, titles):
    shown = lambda: sorted(page.locator(".wall .card h3").all_inner_texts())  # noqa: E731
    assert eventually(lambda: shown() == sorted(listed(titles))), shown()


@then(names('no card has a "{label}" button'))
def no_button(page, label):
    expect(page.locator(".wall").get_by_role("button", name=label)).to_have_count(0)


@then(names('the chip "{chip}" counts {n:d}'))
def chip_counts(page, chip, n):
    expect(page.locator(".bar .chip", has_text=re.compile(rf"^{chip}\d")).locator("b")).to_have_text(str(n))


@then(parsers.parse("the wall shows {n:d} card(s)"))
def wall_count(page, n):
    expect(page.locator(".wall .card")).to_have_count(n)


@then(names('the card "{title}" has no "{label}" link'))
def no_link(page, title, label):
    expect(card(page, title).get_by_role("link", name=label)).to_have_count(0)


@then(names('the card "{title}" links "{label}" to "{href}"'))
def links(page, title, label, href):
    expect(card(page, title).get_by_role("link", name=label)).to_have_attribute("href", href)


@then(names('the card "{title}" shows "{text}"'))
def card_shows(page, title, text):
    expect(card(page, title)).to_contain_text(text)


@then(names('the numbers say "{text}"'))
def numbers(page, text):
    squash = lambda texts: [re.sub(r"\s+", "", t) for t in texts]  # noqa: E731
    assert squash(page.locator(".nums > div").all_inner_texts()) == squash(listed(text))


def video(page: Page, key):
    return page.evaluate("() => window.__videos()").get(key, {})


@then(names('the video "{key}" is "{status}" at "{version}" with a cover'))
def video_ready(page, key, status, version):
    want = lambda v: v.get("status") == status and v.get("version") == version and v.get("thumb")  # noqa: E731
    assert eventually(lambda: want(video(page, key))), video(page, key)


@then(names('the video "{key}" has the poster "{picture}"'))
def video_poster(page, key, picture):
    uploaded = "cover-" + re.sub(r"\W", "", picture)  # the fake uploads' id: the file it was given
    assert eventually(lambda: video(page, key).get("thumb") == uploaded), video(page, key)


@then(names('the poster of "{title}" says "{text}"'))
def poster_says(page, title, text):
    expect(card(page, title).locator(".poster .kindtag")).to_have_text(text)


@then(names('the card "{title}" shows the picture "{thumb}"'))
def card_picture(page, title, thumb):
    expect(card(page, title).locator(".poster img")).to_have_attribute("src", f"/_blob/{thumb}")


@then(names('the card "{title}" shows its poster'))
def card_poster(page, title):
    expect(card(page, title).locator(".poster img")).to_have_attribute("src", re.compile(r"^/_blob/"))


@then(parsers.parse("the Share list holds {n:d} video(s)"))
def share_count(page, n):
    assert eventually(lambda: len(page.evaluate("() => window.__videos()")) == n)


@then(names('the video "{key}" has "{field}" "{value}"'))
def video_has(page, key, field, value):
    assert eventually(lambda: str(video(page, key).get(field)) == value), video(page, key)


@then(names('the video "{key}" has no Drive link, so it never opens v1'))
def video_unlinked(page, key):
    assert eventually(lambda: video(page, key).get("version") == "v2" and not video(page, key).get("drive")), video(
        page, key
    )


@then(names('the request copied for Claude says "{text}"'))
def request_copied(page, text):
    copied = lambda: page.evaluate("navigator.clipboard.readText()")  # noqa: E731
    assert eventually(lambda: text in copied()), copied()


@given("the page may not write to the clipboard")
def no_clipboard(page):
    page.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(new Error('not allowed')); }")


@then(names('the request to copy by hand says "{text}"'))
def request_shown(page, text):
    expect(page.get_by_label("Request for Claude")).to_have_value(re.compile(re.escape(text)))
    assert text in page.evaluate("getSelection().toString()")


@then(names('the review page opened for "{path}"'))
def review_opened(world, path):
    assert eventually(lambda: world.reviews == [path]), world.reviews


@then(names("the store folder form is {shown}"))
def drive_form(page, shown):
    form = page.locator("section.drive form")
    expect(form).to_be_visible() if shown == "shown" else expect(form).to_be_hidden()


@when(names('they open the project card "{name}"'))
def open_card(page, name):
    page.locator("a.card", has_text=name).click()


@when(names('they open "{name}" in the project list'))
def open_listed(page, name):
    page.locator("#nav a", has_text=name).click()


@when(
    parsers.re(
        r'they set the archive to "(?P<name>[^"]*)", layer "(?P<layer>[^"]*)", '
        r'project "(?P<project>[^"]*)", shot from "(?P<a>[^"]*)" to "(?P<b>[^"]*)"'
    )
)
def set_archive(page, name, layer, project, a, b):
    box = page.locator("section.archive")
    box.get_by_label("Archive name").fill(name)
    box.get_by_label("Layer").select_option(layer)
    box.get_by_label("Project").select_option(project)
    box.get_by_label("From shoot date").fill(a)
    box.get_by_label("To shoot date").fill(b)


@then(names('the project list reads "{names}"'))
def project_list(page, names):
    shown = page.locator("#nav .project .id").evaluate_all("ids => ids.map((e) => e.textContent)")
    assert shown == listed(names)


@when(names('they open "{name}" by its title'))
def open_title(page, name):
    page.locator("section.pick h2 a", has_text=name).click()


@then(names('the Edits page shows the projects "{names}"'))
def edits_projects(page, names):
    expect(page.locator("section.pick h2 a")).to_have_text(listed(names))


@then(names('the page does not show "{text}"'))
def page_hides(page, text):
    expect(page.locator("#work")).not_to_contain_text(text)


@then(names('"{name}" plays in place'))
def plays(page, name):
    expect(page.locator("#work figure", has_text=name).locator("video[src^='blob:']")).to_have_count(1)


@when(names('they open the card "{title}" with the keyboard'))
def card_keyboard(page, title):
    card(page, title).focus()
    page.keyboard.press("Enter")


@then(names('the dialog for "{title}" is open'))
def dialog_open(page, title):
    expect(page.locator("dialog[open] h2")).to_have_text(title)


@when("they cancel the dialog")
def cancel_dialog(page):
    page.locator("dialog").get_by_role("button", name="Cancel").click()


@then("no dialog is open")
def no_dialog(page):
    expect(page.locator("dialog")).to_have_count(0)


@when(names('they go through "{way}"'))
def go_through(page, way):
    for place in listed(way):
        if place.startswith("project "):
            page.locator("#nav a", has_text=place.removeprefix("project ")).click()
            expect(page).to_have_url(re.compile(re.escape(place.removeprefix("project ")) + "$"))
        else:
            open_tab(page, place)


@when(parsers.parse("they press Back {n:d} time(s)"))
def press_back(page, n):
    for _ in range(n):
        before = page.evaluate("location.hash")
        page.locator("#back").click()
        page.wait_for_function("(h) => location.hash !== h", arg=before)


@then("the Back button is disabled")
def back_disabled(page):
    expect(page.locator("#back")).to_be_disabled()


@then("the Back button is not shown")
def back_hidden(page):
    expect(page.locator("#back")).to_be_hidden()


@then(names('the Back button says "{label}"'))
def back_label(page, label):
    expect(page.get_by_role("button", name=label, exact=True)).to_be_enabled()


@when("they scroll the work area down")
def scroll_down(page, world):
    world.scrolled = page.evaluate(
        "() => { const w = document.querySelector('#work'); w.scrollTop = 600; return w.scrollTop; }"
    )
    assert world.scrolled > 100, "the page is too short to scroll"


@when("they open a project card in view")
def open_card_in_view(page):
    page.evaluate(
        """() => {
          const top = document.querySelector("#work").getBoundingClientRect().top;
          [...document.querySelectorAll("a.card")].find((c) => c.getBoundingClientRect().top >= top).click();
        }"""
    )  # as a person clicks what they see: no scrolling to it first


@then("the work area is at the top")
def at_top(page):
    assert page.evaluate("document.querySelector('#work').scrollTop") == 0


@then("the work area is where it was")
def where_it_was(page, world):
    at = lambda: page.evaluate("document.querySelector('#work').scrollTop")  # noqa: E731
    assert eventually(lambda: at() == world.scrolled), (at(), world.scrolled)


@then(names('the window title is "{title}"'))
def window_title(page, title):
    expect(page).to_have_title(title)


@then("the work area has the focus")
def work_focused(page):
    assert eventually(lambda: page.evaluate("document.activeElement.id") == "work")


@given(parsers.parse("the screen is {width:d} pixels wide"))
def screen(page, width):
    page.set_viewport_size({"width": width, "height": 860})


@then(names('the page never scrolls sideways on "{way}"'))
def never_sideways(page, way):
    wide = "() => document.scrollingElement.scrollWidth - innerWidth"
    for place in listed(way):
        if not place.startswith("project ") and page.locator("#tabs a").count():
            open_tab(page, place)
        page.wait_for_timeout(200)
        assert page.evaluate(wide) <= 0, f"{place} is {page.evaluate(wide)}px too wide"


@then(names('the project list starts with "{names}"'))
def list_starts(page, names):
    want = listed(names)
    shown = page.locator("#nav .project .id").all_inner_texts()[: len(want)]
    assert shown == want, shown


def listed_project(page, name):
    return page.locator("#nav .project", has=page.get_by_text(name, exact=True))


@then(names('the panel shows "{name}" as "{title}"'))
def panel_title(page, name, title):
    expect(listed_project(page, name).locator("strong")).to_have_text(title)


@then(names('the panel says "{text}" about "{name}"'))
def panel_says(page, text, name):
    expect(listed_project(page, name)).to_contain_text(text)


@then(names('the panel says nothing about sharing "{name}"'))
def panel_no_sharing(page, name):
    expect(listed_project(page, name).locator(".stage")).to_have_count(1)
    expect(page.get_by_label("Sharing")).to_be_hidden()


@then(names('the panel shows the picture "{path}" for "{name}"'))
def panel_picture(page, path, name):
    """Loaded, not only asked for; the desktop app shows a file as a blob, named by its alt text."""
    picture = listed_project(page, name).locator(f'img[alt="{path.split("/")[-1]}"]')
    expect(picture).to_have_count(1)
    assert eventually(lambda: picture.evaluate("i => i.complete && i.naturalWidth > 0"))


@then(names('the store holds the picture "{path}"'))
def picture_made(world, path):
    from PIL import Image

    assert Image.open(world.data / path).size == (360, 640)


@given(names('the clip "{path}" is damaged'))
def clip_damaged(world, path):
    (world.data / path).write_bytes(b"not a video")


@then(names('the panel has "{name}" in view'))
def panel_in_view(page, name):
    expect(listed_project(page, name)).to_be_in_viewport()


@when(names('they pick "{option}" as the panel\'s "{menu}"'))
def panel_menu(page, option, menu):
    page.locator("#nav").get_by_label(menu, exact=True).select_option(label=option)


@when(names('they look for "{words}" in the panel'))
def panel_search(page, words):
    page.get_by_label("Find a project").press_sequentially(words, delay=30)


@when("they press Enter in the panel's search")
def panel_enter(page):
    page.get_by_label("Find a project").press("Enter")


@then(names('the panel\'s search still holds "{words}" and the focus'))
def panel_search_kept(page, words):
    expect(page.get_by_label("Find a project")).to_have_value(words)
    expect(page.get_by_label("Find a project")).to_be_focused()


@when(parsers.parse("they drag the panel's edge by {px:d} pixels"))
def panel_drag(page, px):
    box = page.get_by_role("separator", name="Panel width").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + 50
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + px, y, steps=5)
    page.mouse.up()


@when(names('they press "{key}" on the panel\'s edge'))
def panel_key(page, key):
    page.get_by_role("separator", name="Panel width").press(key)


@when("they double-click the panel's edge")
def panel_reset(page):
    page.get_by_role("separator", name="Panel width").dblclick()


@then(parsers.parse("the panel is {px:d} pixels wide"))
def panel_wide(page, px):
    wide = lambda: round(page.locator("#nav").bounding_box()["width"])  # noqa: E731
    assert eventually(lambda: abs(wide() - px) <= 1), wide()


@then(parsers.parse("the project list holds {n:d} projects"))
def list_count(page, n):
    expect(page.locator("#nav a")).to_have_count(n + 1)  # and All projects


@then(parsers.parse("the Edits page shows {n:d} projects with {k:d} versions"))
def edits_count(page, n, k):
    expect(page.locator("section.pick")).to_have_count(n)
    shown = [c for c in captions(page, "section.pick") if VIDEO.search(c)]
    assert len(shown) == k, len(shown)


# The review page


@given(names('the review page of shoot "{shoot}" is open'))
def review_open(page, world, request, shoot):
    world.shoot = world.data / f"silver/annotations/{shoot}.json"
    clips = {s["src"]: world.data / s["src"] for s in json.loads(world.shoot.read_text())["segments"]}
    server = ThreadingHTTPServer(("127.0.0.1", 0), review.handler(Path(f"silver/annotations/{shoot}.json"), clips))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    request.addfinalizer(server.shutdown)
    page.goto(f"http://127.0.0.1:{server.server_port}")
    expect(page.locator("#saved")).to_have_text("All changes saved")


def segment_card(page: Page, n):
    return page.locator("#grid article").nth(n - 1)


def saved(world, n):
    return json.loads(world.shoot.read_text())["segments"][n - 1]


def lessons(world):
    file = world.data / "silver/annotations/lessons.json"
    return [x["rule"] for x in json.loads(file.read_text())] if file.exists() else []


def wait_saved(page: Page):
    expect(page.locator("#saved")).to_have_text(re.compile("^All changes saved · "))


@then(parsers.parse("the review shows {n:d} of {total:d} segments"))
def review_shows(page, n, total):
    expect(page.locator("#shown")).to_have_text(f"Showing {n} of {total}")
    expect(page.locator("#grid article")).to_have_count(n)


@then(names('the review numbers say "{text}"'))
def review_numbers(page, text):
    expect(page.locator("#stats")).to_have_text(text)


@when(names('they pick "{chip}" in the "{bar}" filter'))
def review_filter(page, chip, bar):
    page.locator(f"#{bar} .chip", has_text=re.compile(f"^{re.escape(chip)}$")).click()


@when(names('they press "{button}" on segment {n:d} of the review'))
def review_press(page, button, n):
    segment_card(page, n).get_by_role("button", name=button, exact=True).click()
    wait_saved(page)


@then(names('the review saves segment {n:d} as "{verdict}"'))
def review_verdict(world, n, verdict):
    want = None if verdict == "none" else verdict
    assert eventually(lambda: saved(world, n).get("verdict") == want), saved(world, n)


@then(names('the review saves segment {n:d} with "{key}" "{value}"'))
def review_field(world, n, key, value):
    want = None if value == "none" else value
    got = lambda: saved(world, n).get(key)  # noqa: E731
    assert eventually(lambda: (None if got() is None else str(got())) == want), saved(world, n)


@when(names('they write "{reason}" as the reason of segment {n:d}'))
def review_reason(page, reason, n):
    segment_card(page, n).get_by_placeholder("Why? e.g. about to fall").fill(reason)
    wait_saved(page)


@when(names('they write "{note}" as the directions of segment {n:d}'))
def review_note(page, note, n):
    segment_card(page, n).get_by_placeholder("Directions for Claude").fill(note)
    wait_saved(page)


@when(names('they tick "{label}" on segment {n:d}'))
def review_tick(page, label, n):
    segment_card(page, n).get_by_label(label).check()
    wait_saved(page)


@then(names('the lessons hold "{rule}"'))
def lessons_hold(page, world, rule):
    expect(page.locator("#lessons li")).to_contain_text([rule])
    assert eventually(lambda: lessons(world) == [rule]), lessons(world)


@then("the lessons hold nothing")
def lessons_empty(page, world):
    expect(page.locator("#lessons li")).to_have_count(0)
    assert eventually(lambda: lessons(world) == []), lessons(world)


@when(names('they forget the lesson "{rule}"'))
def forget(page, rule):
    page.get_by_role("button", name="Forget " + rule).click()
    wait_saved(page)


@when(names('they add the lesson "{rule}"'))
def add_lesson(page, rule):
    page.get_by_label("New lesson").fill(rule)
    page.locator("#add-lesson button").click()
    wait_saved(page)


@when(parsers.parse("they press star {n:d} on segment {k:d} {times:d} time(s)"))
def press_star(page, n, k, times):
    for _ in range(times):
        segment_card(page, k).locator(".stars button").nth(n - 1).click()
    wait_saved(page)


@when(names('they tag segment {n:d} with the project "{typed}"'))
def tag_project(page, n, typed):
    box = segment_card(page, n).get_by_label("Project this take is for")
    box.fill(typed)
    box.press("Tab")
    wait_saved(page)


@when(names('they set segment {n:d} to show "{label}"'))
def set_label(page, n, label):
    segment_card(page, n).get_by_label("What it shows").select_option(label=label)
    wait_saved(page)


@then(names('the first segment of the review runs "{times}"'))
def first_runs(page, times):
    expect(segment_card(page, 1).locator(".src small")).to_have_text(times)


def test_the_friends_wall_asks_for_no_computer():
    """A page that asks for the computer can't be shared by invitation (decisions/sharing.md)."""
    web = Path(studio.__file__).parent / "web"
    wall = (web / "wall.html").read_text() + (web / "wall.js").read_text()
    assert "full-access" not in wall and '"desktop"' not in wall
