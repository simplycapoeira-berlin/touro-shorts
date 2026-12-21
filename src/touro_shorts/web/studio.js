// The app: one page for the stages, Ingest, Clips, Edits and Share, and the Jobs history (PRODUCT.md). Two backends
// with the same seven calls, state() · media(path, saying) · chat(message, onEvent) · upload(file) · review(shoot) ·
// step(name, args) · login(), plus open(path) where the computer's own player can take a file: local.js when
// `touro-shorts studio` serves it, desktop.js in the installed app.
// Share is the friends' wall, an artifact of its own (wall.html) shown inside the Share tab: the app hands it
// each version to add. Opened from its link without the installed app, this page shows only that wall.
import { $, alertBox, el, fileName, problem, solved } from "./dom.js";
import * as local from "./local.js";
import { connect, findRepo, savedRepo, setIcon } from "./desktop.js";
import { draw, kind, marks, STAGES } from "./views.js";
import { share, WALL } from "./share.js";
import { arrived, chat, mic, say } from "./chat.js";
import * as places from "./places.js";

const app = { page: "ingest", project: "", friend: false, drafts: new Map(), saved: new Map(), data: { inbox: [], shoots: [], projects: [], jobs: [] } };

// The page lives in the URL (#ingest, #clips-<project>, #edits-<project>, #share, #jobs), so back and
// forward work. Plain names only: a claude.ai artifact passes no "/" in its hash; project folders are slugs.
function route() {
  const hash = location.hash.slice(1), [stage] = hash.match(/^(clips|edits)(?=-)/) || [""];
  const project = stage ? hash.slice(stage.length + 1) : "";
  const page = app.friend ? "share" : stage || STAGES.find(([p]) => p === hash)?.[0] || "ingest";
  Object.assign(app, { page, project });
  document.body.classList.toggle("friend", app.friend);
}

// A touro-shorts folder older than this page says less about each project: the page fills in what it
// lacks, so every tab still draws, and asks for an update (the app and the folder update apart).
const NEWER = ["clips", "out", "gold", "segments", "silver"];
const OLD = "The touro-shorts folder on this computer is older than this app: update it (git pull), then move its data into the store (touro-shorts migrate).";
// Newest shoot first: projects are named by their date (YYMMDD-move), same day in name order.
const day = (p) => +(p.name.match(/^\d{6}/) || [0])[0];
function complete(data) {
  data.projects.sort((a, b) => day(b) - day(a) || a.name.localeCompare(b.name));
  const old = !("jobs" in data) || "phone" in data || data.projects.some((p) => NEWER.some((k) => !(k in p)));  // phone: before the store
  for (const p of data.projects) for (const k of NEWER) p[k] ??= [];
  return Object.assign(data, { old, jobs: data.jobs || [] });
}

async function refresh(given = null) {  // given: the state the store's watcher already read
  try {
    if (!given) told = null;  // read now: newer than anything the watcher sent
    app.data = complete(given || (await app.backend.state()));
  } catch (error) {
    problem("Can't read the projects", `${error.message}. Is the store folder synced, and does \`uv run touro-shorts state\` work in the touro-shorts folder?`);
  }
  arrived(app.backend, app.data.projects.flatMap((p) => p.out));
  draw(app);
  if (app.data.old) $("#status").textContent = OLD;
  else if (!app.data.drive && !app.looked) {  // once: find the store in Drive by itself
    app.looked = true;
    step("store", [], "Looking for the store in your Drive…", { quiet: true });  // not found: the Store card says what to do
  }
}

// New results show by themselves: whenever the store changes (a render from the chat, a step, another
// account's work synced in by Drive), the page reads it again. It never redraws under the person: while
// a video plays, a field is typed in or a Remove waits for its second press, a button offers the update.
const SHOW = "New results are in: show them";
let reading = false, again = false;
let told = null;  // the newest state the watcher sent, until it is drawn
function changed(given = null) {
  told = given || told;
  if (app.page === "share") return;  // Share follows the database by itself
  if (reading) return void (again = true);  // one read at a time; a change during it reads once more
  const work = $("#work"), held = work.querySelector("[data-armed], [data-dirty], input:focus, textarea:focus, select:focus");
  const watching = [...work.querySelectorAll("video")].some((v) => app.backend.onDemand || !v.paused || v.currentTime > 0);
  if (!held && !watching) return void latest();
  const show = () => { $("#status").textContent = ""; latest(); };
  $("#status").replaceChildren(el("button", { className: "ask", type: "button", textContent: SHOW, onclick: show }));
}
async function latest() {
  const work = $("#work"), top = work.scrollTop, page = scrollY, given = told;
  told = null;
  reading = true;
  await refresh(given).finally(() => { reading = false; });
  work.scrollTop = top;  // the same place on the page, now with what's new
  scrollTo(0, page);
  if (again) {
    again = false;
    changed();
  }
}

async function upload(files) {
  const added = [], refused = [];
  for (const [i, file] of [...files].entries()) {
    $("#status").textContent = `Uploading ${i + 1}/${files.length}: ${file.name}`;
    const { ok, text } = await app.backend.upload(file).catch((error) => ({ ok: false, text: error.message }));
    if (ok) added.push(text); else refused.push(`${file.name}: ${text}`);
  }
  $("#status").textContent = "";
  if (refused.length) problem(`${refused.length} of ${files.length} file(s) didn't go into the inbox`, refused.join(" · "));
  location.hash = "ingest";
  await refresh();
  if (added.length) app.send(`I just added ${added.join(", ")}. What do they show, and what should we make?`);
}

// A step the page runs itself, then shows what changed on disk. One at a time: a second press
// while the first runs would cut or copy the same files at once.
// A step that stops says so in red, with its reason; `quiet` is for the page's own tries on load.
let running = false;
async function step(name, args, doing, { quiet = false } = {}) {
  if (running) {  // never silent: say why this press did nothing
    $("#status").textContent = "Still working on the last step: wait for it to finish, then try again.";
    return { ok: false, text: "", busy: true };
  }
  running = true;
  $("#status").textContent = doing;
  const { ok, text } = await app.backend.step(name, args)
    .catch((error) => ({ ok: false, text: error.message }))
    .finally(() => { running = false; });
  $("#status").textContent = ok ? text.trim().split("\n").pop() : "";
  if (ok) solved();
  else if (!quiet) problem(`${doing.replace(/…$/, "")} didn't work`, text.trim() || `touro-shorts ${name} stopped without saying why`);
  await refresh();
  return { ok, text };
}

// Share with friends: the render joins the wall as ready, its poster a frame of the video itself that
// `share` picks (layers.poster), so friends see what it's about. A cover shared alone joins it as a
// thumbnail, its own picture as the poster. Its Download is the file's own Drive link, when `share` can
// name it (layers.drive_id). The wall writes it to its own list; this page only hands it over.
async function promote(p, render) {
  const { ok, text } = await step("share", [p.name, render], `Sharing ${render}…`);
  if (!ok || !wall.handle) return;
  const said = (key) => (text.match(new RegExp(`^${key}: (\\S+)$`, "m")) || [])[1] || "";
  const picture = kind(render) === "thumbnail" ? p.out.find((f) => fileName(f) === render) : said("poster");
  try {
    const poster = picture ? { name: fileName(picture), data: await dataUrl(await app.backend.media(picture)) } : null;
    await toWall({ project: p.name, render, link: said("link"), poster });
  } catch (error) {
    problem(`${render} is in gold, but not on the friends' wall`, error.message);
  }
}

const dataUrl = async (url) => {
  const picture = await (await fetch(url)).blob();
  return new Promise((done, failed) => Object.assign(new FileReader(), { onload: (e) => done(e.target.result), onerror: failed }).readAsDataURL(picture));
};

// The wall inside the Share tab: rendered once, kept while other tabs are open (hidden), so a version
// shared from Edits reaches it at once. Each ask waits for the wall's answer, one at a time.
const wall = { handle: null, input: {}, waiting: new Map(), queue: Promise.resolve() };
const call = () => ({ server: "Artifacts", tool: "render_artifact", input: { slug: WALL, input: wall.input } });
const ANSWER = 60000;
function toWall(ask) {
  const nonce = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  const send = () => new Promise((done, failed) => {
    const timer = setTimeout(() => answer({ failed: nonce, why: "the friends' wall didn't answer. Open the Share tab and try again." }), ANSWER);
    wall.waiting.set(nonce, (said) => (clearTimeout(timer), said.done ? done() : failed(new Error(String(said.why || "the wall said no")))));
    wall.input = { editor: !app.friend, share: { ...ask, nonce } };
    wall.handle.update(call());
  }).finally(() => {
    wall.input = { editor: !app.friend };  // cleared, so the wall never adds it twice
    wall.handle.update(call());
  });
  return (wall.queue = wall.queue.then(send, send));
}
function answer(said) {
  if (Array.isArray(said?.list)) return onWall(said.list);
  const nonce = said && typeof said === "object" && String(said.done || said.failed || "");
  wall.waiting.get(nonce)?.(said);
  wall.waiting.delete(nonce);
}

// Which versions friends can see: Edits marks each one that is on the wall, with its status there.
function onWall(list) {
  app.onWall = new Map(list.filter((v) => v && typeof v === "object").map((v) => [`${v.project}/${v.file}`, String(v.status || "")]));
  marks(app);
}

async function showWall(embed) {
  const host = $("#wall");
  $("#wall-link").href = WALL;
  wall.input = { editor: !app.friend };
  const handle = await embed.render?.(host, call()).catch(() => null);
  if (!handle) return;
  wall.handle = handle;
  handle.onMessage?.(answer);
  document.body.classList.add("walled");
}

// The friends' wall where the page runs on claude.ai; the gold on this computer for `touro-shorts studio`.
function services() {
  app.shareView = share(app);
  if (!window.claude) return;
  window.claude.use("embed").catch(() => null).then((embed) => {
    app.checked = true;
    if (embed) showWall(embed);
    if (app.page === "share") draw(app);
  });
}

function start(backend) {
  Object.assign(app, {
    backend,
    step,
    promote,
    redraw: () => draw(app),
    send: chat(backend, refresh),
    draft: (text) => { $("#text").value = text; $("#text").focus(); },
    review: (shoot) => {
      $("#status").textContent = "Opening the review page in your browser (previews can take a minute)…";
      backend.review(shoot);
    },
  });
  $("#form").onsubmit = (e) => { e.preventDefault(); app.send($("#text").value); };
  $("#text").onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); app.send($("#text").value); } };
  addEventListener("dragover", (e) => { e.preventDefault(); document.body.classList.add("dragging"); });
  addEventListener("dragleave", (e) => { if (!e.relatedTarget) document.body.classList.remove("dragging"); });
  addEventListener("drop", (e) => { e.preventDefault(); document.body.classList.remove("dragging"); upload(e.dataTransfer.files); });
  addEventListener("hashchange", () => {
    const back = places.moved();
    route();
    draw(app);
    places.settle(back);
    $("#work").focus({ preventScroll: true });  // screen readers start at the new page, not at the tab pressed
  });
  $("#back").onclick = places.back;
  route();
  services();
  mic();
  refresh();
  backend.watch?.(changed);
}

// A friend: no editing computer here, only the gold videos everyone was given.
async function friend(desktop) {
  app.friend = true;
  route();
  services();
  draw(app);
  if (desktop) offer(desktop, await desktop.install.state().catch(() => "unavailable"));
}

// The editor lives in the installed app: install it, or open it once installed. Every answer shows,
// since installing an app that is already there opens nothing, and older desktop apps have no open().
// In a browser (unavailable) friends see no button: the editor isn't for them.
const SAID = {
  installed: "The editor app is installed: open Touro Shorts from your Applications or the Dock.",
  failed: "Try Install as app in this page's menu in the Claude desktop app.",
};
function offer(desktop, state) {
  const open = state === "installed" && desktop.install.open;
  if (state === "opened" || state === "cancelled") return;  // the button stays for another try
  if (state === "failed") return void problem("The install didn't work", SAID.failed);
  if (!open && state !== "available") return void (state in SAID && ($("#status").textContent = SAID[state]));
  const act = async () => {
    const answer = await desktop.install[open ? "open" : "request"]().catch((error) => (error.message.startsWith("EPERM") ? "cancelled" : "failed"));
    offer(desktop, answer);
  };
  $("#status").replaceChildren(el("button", { className: "ask", type: "button", textContent: open ? "Open the editor app" : "Edit on this computer", onclick: act }));
}

// In the desktop app: find the repo by itself, and ask only when it isn't in the home folder.
async function open(desktop) {
  $("#work").replaceChildren(el("p", { className: "empty", textContent: "Looking for the touro-shorts folder on this computer…" }));
  const saved = savedRepo();
  if (saved) return connect(desktop, saved).then(start, (error) => setup(desktop, error));
  const found = await findRepo(desktop).catch(() => "");
  return found ? connect(desktop, found).then(start, (error) => setup(desktop, error)) : setup(desktop);
}

function setup(desktop, failed = null) {
  const folder = el("input", { id: "repo", value: savedRepo(), placeholder: "~/Documents/touro-shorts", "aria-label": "touro-shorts folder" });
  const error = el("div");
  const say = (err) => error.replaceChildren(alertBox("Couldn't open that folder", err.message));
  const why = el("p", { textContent: "It's the app's own folder, the one you got from GitHub, with src and data inside. I couldn't find it in your home folder, so type its path. The shared Drive folder comes next, and I look for that one by myself." });
  const form = el("form", { id: "setup" }, el("h2", { textContent: "Where is the touro-shorts folder?" }), why, folder, el("button", { textContent: "Open" }), error);
  form.onsubmit = async (e) => {
    e.preventDefault();
    try {
      start(await connect(desktop, folder.value));
    } catch (err) {
      say(err);
    }
  };
  if (failed) say(failed);
  $("#work").replaceChildren(form);
}

// Auto, Light or Dark, kept like the Shorts manager kept it (sc-theme).
function theme(choice) {
  if (choice === "light" || choice === "dark") document.documentElement.dataset.sc = choice;
  else delete document.documentElement.dataset.sc;
  for (const b of document.querySelectorAll("#theme button")) b.setAttribute("aria-pressed", String(b.dataset.t === (choice || "auto")));
  try { localStorage.setItem("sc-theme", choice || "auto"); } catch { /* a preference, not data */ }
}
let saved = "auto";
try { saved = localStorage.getItem("sc-theme") || "auto"; } catch { /* private mode */ }
theme(saved);
$("#theme").onclick = (e) => e.target.dataset.t && theme(e.target.dataset.t);

// Whatever else breaks still says so, never a click with no effect at all.
const reason = (e) => e?.message || String(e ?? "unknown error");
addEventListener("error", (e) => problem("Something in the app broke", `${reason(e.error ?? e)}. Tell Claude in the chat what you pressed.`));
addEventListener("unhandledrejection", (e) => problem("Something in the app broke", `${reason(e.reason)}. Tell Claude in the chat what you pressed.`));

const desktop = await window.claude?.use("desktop");
if (desktop?.fs) setIcon(desktop).catch(() => {});
if (!window.claude) start(local);
else if (desktop?.fs) open(desktop);
else friend(desktop);
