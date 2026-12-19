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
from urllib.parse import quote

import pytest
from playwright.sync_api import Page, expect, sync_playwright
from pytest_bdd import given, parsers, scenarios, then, when

from app_world import Claude, Desktop, clip, files, shoot
from touro_shorts import studio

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
    context.set_default_timeout(8000)
    yield context.new_page()
    context.close()


@pytest.fixture
def world(browser, tmp_path, monkeypatch, tmp_path_factory):
    assert browser.is_connected()  # launched first: Playwright finds its browsers under the real HOME
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # nothing of this computer's own folders is seen
    (tmp_path / "home").mkdir()
    return SimpleNamespace(
        root=tmp_path, env=monkeypatch, claude=Claude(), videos=[], install=None, cache=tmp_path_factory.getbasetemp()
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
    data, drive = shoot(world.root, clip(world.cache))
    world.data, world.drive = data, drive
    world.env.setenv("TOURO_DATA", str(data))
    world.env.setenv("TOURO_DRIVE", str(drive))
    world.env.setattr(studio, "chat", world.claude)


@given(parsers.parse("the inbox holds {n:d} clip(s)"))
def inbox_holds(world, n):
    inbox = world.data / "in"
    for old in inbox.glob("*"):
        old.unlink()
    for i in range(n):
        (inbox / f"IMG_95{i:02d}.MOV").write_bytes(b"clip")


@given("this computer has no shared Drive")
def no_drive(world):
    world.env.delenv("TOURO_DRIVE")


@given("Claude can't be started")
def no_claude(world):
    world.claude.missing = True


@given("Claude answers slowly")
def slow_claude(world):
    world.claude.delay = 1.5


@given("the Share list holds these videos")
def share_list(world, datatable):
    head, *rows = datatable
    for row in rows:
        video = {k: v for k, v in zip(head, row, strict=True) if v and k != "id"}
        video["views"] = int(video.get("views", 0))
        world.videos.append({"id": row[0], "data": video})


# Given: who opens the app, and where


def open_app(page: Page, url, world, desktop=None):
    if desktop is not None or world.videos or world.install:
        seed = {"videos": world.videos, "desktop": desktop is not None, "install": world.install}
        page.add_init_script(f"window.__seed = {json.dumps(seed)};\n{FAKE_CLAUDE}")
    page.goto(url)


@given("an editor opens the studio")
def editor_opens(page, url, world):
    page.goto(url)
    expect(page.locator("#tabs a")).to_have_count(5)
    settled(page)
    world.page = page


@when("a friend opens the shared link")
def friend_opens(page, url, world):
    open_app(page, url, world)
    expect(page.locator(".wall .card").first).to_be_visible()
    world.page = page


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
    expect(page.locator("#send")).to_be_enabled()


@when(names('they press "{label}"'))
def press(page, label):
    page.get_by_role("button", name=label, exact=True).first.click()
    settled(page)


@when(names('they double-click "{label}"'))
def double_click(page, label):
    page.get_by_role("button", name=label, exact=True).first.dblclick()
    settled(page)
    page.wait_for_timeout(1500)  # the second press's step too


@when(names('they press "{label}" on "{name}"'))
def press_on(page, label, name):
    page.locator("#work figure", has_text=name).get_by_role("button", name=label, exact=True).click()
    settled(page)


@when(parsers.parse('they set segment {n:d} to {start} to {end} as "{verdict}"'))
def set_segment(page, n, start, end, verdict):
    seg = page.locator("figure.segment").nth(n - 1)
    seg.locator("input").nth(0).fill(start)
    seg.locator("input").nth(1).fill(end)
    seg.locator("select").select_option(verdict)
    seg.get_by_role("button", name="Save").click()
    settled(page)


@when(parsers.parse("they wait {seconds:f} seconds"))
def wait(page, seconds):
    page.wait_for_timeout(seconds * 1000)


@when(names('they send "{message}" by pressing {key}'))
def send(page, message, key):
    page.locator("#text").fill(message)
    if key == "Send":
        page.locator("#send").click()
    else:
        page.locator("#text").press(key)


@when(names('they press the suggestion "{chip}"'))
def suggestion(page, chip):
    page.locator("#chips button", has_text=chip).click()


@when(names('they filter by "{chip}"'))
def filter_by(page, chip):
    page.locator(".bar .chip", has_text=re.compile(rf"^{chip}\d")).click()


@when(names('they search for "{words}"'))
def search(page, words):
    page.locator("#q").press_sequentially(words, delay=30)  # typed, as a person types


def card(page: Page, title):
    return page.locator(".wall .card").filter(has=page.locator("h3", has_text=re.compile(f"^{re.escape(title)}$")))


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


@when("they pick the folder of the shared Drive")
def pick_drive(page, world):
    page.locator("section.drive input").fill(str(world.drive))
    page.get_by_role("button", name="Use this folder").click()
    settled(page)


# Then: what they see


@then(names('the page is "{name}"'))
def page_is(page, name):
    expect(page.locator("body")).to_have_attribute("data-page", name)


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


@then(names('the chat shows "{text}"'))
def chat_shows(page, text):
    expect(page.locator("#log")).to_contain_text(text)


@then(names('the chat plays "{path}"'))
def chat_plays(page, path):
    expect(page.locator(f'#log video[src="/file/{quote(path, safe="")}"]')).to_have_count(1)


@then(names("Claude was asked {n:d} time(s)"))
def claude_asked(page, world, n):
    page.wait_for_timeout(300)
    expect(page.locator("#send")).to_be_enabled()
    assert len(world.claude.asked) == n, world.claude.asked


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


@then(names('the status starts with "{text}"'))
def status_starts(page, text):
    expect(page.locator("#status")).to_have_text(re.compile("^" + re.escape(text)))


@then(names('the Drive card says "{text}"'))
def drive_card(page, text):
    expect(page.locator("section.drive h3")).to_have_text(text)


@then("the Drive card names the shared Drive")
def drive_named(page, world):
    expect(page.locator("section.drive h3")).to_have_text(f"…/{world.drive.parent.name}/drive")


@then(names('the project card "{name}" says "{text}"'))
def project_card(page, name, text):
    expect(page.locator("a.card", has_text=name).locator("small").last).to_have_text(text)


@then(names('the {layer} layer holds "{paths}"'))
def layer_holds(world, layer, paths):
    folder = world.drive / layer
    want = {p for p in files(folder) if p.startswith("inbox/")} | set(listed(paths))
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


@then(names('"{name}" shows the button "{label}"'))
def shows_button(page, name, label):
    expect(page.locator("#work figure", has_text=name).get_by_role("button", name=label, exact=True)).to_be_visible()


@then(names('the message box holds "{text}"'))
def message_box(page, text):
    expect(page.locator("#text")).to_have_value(text)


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


@then(parsers.parse("the Share list holds {n:d} video(s)"))
def share_count(page, n):
    assert eventually(lambda: len(page.evaluate("() => window.__videos()")) == n)


@then(names('the video "{key}" has "{field}" "{value}"'))
def video_has(page, key, field, value):
    assert eventually(lambda: str(video(page, key).get(field)) == value), video(page, key)
