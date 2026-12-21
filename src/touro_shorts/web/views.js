// What the app shows in Ingest, Clips, Edits and Jobs: footage, segments, versions, history, and suggested
// asks (Share is share.js).
// `app` is the studio's state and actions (studio.js); these functions only draw it.
import { $, alertBox, el, fileName, problem } from "./dom.js";
import * as places from "./places.js";
import { segmentCard } from "./trim.js";

const isImage = (path) => /\.(jpe?g|png)$/i.test(path);

// A render, clip or cover. Where every video costs memory (the desktop app), it loads on a click. When it
// can't be shown, the tile says why in red, and where the computer can, offers its own player instead.
export function player(backend, path, at = null) {
  const box = el("div", { className: "media" });
  const show = async (autoplay) => {
    box.replaceChildren(el("p", { className: "empty", textContent: "Loading…" }));
    try {
      const url = await backend.media(path, (text) => box.replaceChildren(el("p", { className: "empty", textContent: text })));
      const src = url + (at === null ? "" : `#t=${at}`);
      const media = isImage(path)
        ? el("img", { src, alt: fileName(path) })
        : el("video", { src, controls: true, preload: "metadata", playsInline: true, autoplay });
      media.onerror = () => failed(new Error(isImage(path) ? "the picture is damaged or in a format this app can't show" : "this app can't decode the video (its codec or file may be damaged)"));
      box.replaceChildren(media);
    } catch (error) {
      failed(error);
    }
  };
  const failed = (error) => {
    const open = backend.open ? [el("button", { type: "button", textContent: "Open on this computer", onclick: () => backend.open(path).catch((e) => problem(`Couldn't open ${fileName(path)}`, e.message)) })] : [];
    const retry = el("button", { type: "button", textContent: "Try again", onclick: () => show(true) });
    box.replaceChildren(alertBox(`Can't play ${fileName(path)} here`, error.message, retry, ...open));
  };
  box.load = () => (box.querySelector("video") ? Promise.resolve() : show(false));  // for a page that drives the video
  if (backend.onDemand && !isImage(path)) {
    box.append(el("button", { className: "load", type: "button", textContent: "▶ Play", onclick: () => show(true) }));
  } else near(box, () => show(false));
  return box;
}

// A tile loads its picture or video only once it is about to scroll into view: a big Edits page holds
// hundreds of versions, and asking for all of them at once took seconds before anything showed.
const NEAR = "600px";
const waiting = new WeakMap();
const seen = typeof IntersectionObserver === "function" && new IntersectionObserver((entries) => {
  for (const e of entries) {
    if (!e.isIntersecting) continue;
    seen.unobserve(e.target);
    waiting.get(e.target)?.();
  }
}, { rootMargin: NEAR });
function near(box, load) {
  if (!seen) return load();
  waiting.set(box, load);
  seen.observe(box);
}

function tile(app, path, asks, note = "") {
  const buttons = asks.map(([label, onclick]) => el("button", { className: "ask", type: "button", textContent: label, onclick }));
  const tag = note ? [el("strong", { className: "tag", textContent: note })] : [];
  return el("figure", {}, player(app.backend, path), el("figcaption", {}, fileName(path), ...tag, el("div", {}, ...buttons)));
}

const grid = (tiles, empty) => (tiles.length ? el("div", { className: "grid" }, ...tiles) : el("p", { className: "empty", textContent: empty }));

// The stages, one per layer (PRODUCT.md), then the history. A friend's view of the shared app has only Share.
export const STAGES = [["ingest", "Ingest", "bronze"], ["clips", "Clips", "silver"], ["edits", "Edits", "gold"], ["share", "Share", "friends"], ["jobs", "Jobs", "history"]];

// A place's name as people say it: "Clips · 261218-armada" for #clips-261218-armada.
export function placeName(hash) {
  const [, page = "", project = ""] = hash.match(/^#?([a-z]+)(?:-(.+))?$/) || [];
  const label = STAGES.find(([p]) => p === page)?.[1] || "Ingest";
  return project ? `${label} · ${project}` : label;
}

// Clips and Edits keep the project that is open, so switching between them stays on it.
function tabs(app) {
  const href = (page) => "#" + page + (app.project && ["clips", "edits"].includes(page) ? "-" + app.project : "");
  const tab = ([page, label, layer], i) => el("a", { href: href(page), "aria-current": String(app.page === page) }, `${i + 1} · ${label}`, el("small", { textContent: layer }));
  $("#tabs").replaceChildren(...(app.friend ? [] : STAGES.map(tab)));
  document.body.dataset.page = app.page;
  const where = placeName("#" + app.page + (app.project ? "-" + app.project : ""));
  document.title = app.friend ? "Touro Shorts" : `${where} · Touro Shorts`;
  const behind = places.behind();
  Object.assign($("#back"), { disabled: !behind, title: behind ? "Back to " + placeName(behind) : "Nowhere to go back to yet" });
  $("#back").setAttribute("aria-label", $("#back").title);
}

const renders = (p) => p.out.filter((f) => !isImage(f));
export const kind = (f) => (isImage(f) ? "thumbnail" : "video");  // what a file in gold is (layers.kind)

function nav(app) {
  const item = (p) => el("a", { href: `#${app.page}-${p.name}`, "aria-current": String(app.project === p.name) }, p.name, el("small", { className: "stage " + p.stage, textContent: p.stage }));
  $("#nav").replaceChildren(el("a", { href: "#" + app.page, "aria-current": String(!app.project) }, "All projects"), el("h2", { textContent: "Projects" }), ...app.data.projects.map(item));
}

// What the Projectify button asks: Claude groups the inbox by the video each clip serves, then waits.
const PROJECTIFY = `Projectify the inbox. Look at frames of every clip in bronze/inbox/ and say what each shows and whether the take is usable.
Group the usable clips by the video they are for: an existing project in the store, or a new one named by the shoot date and the move (e.g. 261218-meia-lua-de-frente).
For each group give its goal: the video type (sequence or educational) and what the video should show or teach.
Annotate the clips as a shoot dated today, tagging every segment with its project.
Then show me the groups as a short list and wait: run \`touro-shorts sort\` only after I say OK.`;

// The store: the shared Drive folder with the three layers, found by itself or picked once.
function drive(app) {
  const path = app.data.drive;
  const folder = el("input", { placeholder: "~/Library/CloudStorage/GoogleDrive-…/My Drive/…/touro-shorts", "aria-label": "Store folder", value: path || "" });
  const pick = el("form", { className: "row folder", hidden: Boolean(path) }, folder, el("button", { className: "ask", textContent: "Use this folder" }));
  pick.onsubmit = (e) => { e.preventDefault(); app.step("store", [folder.value.trim()], "Checking that folder…"); };
  const find = el("button", { className: "ask", type: "button", textContent: "Find it again", onclick: () => app.step("store", [], "Looking for the store in your Drive…") });
  const change = el("button", { className: "ask", type: "button", textContent: "Change", onclick: () => { pick.hidden = !pick.hidden; } });
  const where = path ? `…/${path.split("/").slice(-2).join("/")}` : "Not found yet";
  const help = path ? "Everything lives here: everyone who syncs this folder sees the same bronze, silver, gold, archives and jobs." : "Pick the folder that holds bronze, silver and gold, as Google Drive for desktop shows it in Finder. An empty folder works too: I start the store in it.";
  return el("section", { className: "drive" + (path ? " ok" : "") },
    el("p", { className: "kick", textContent: "Store" }),
    el("h3", { textContent: where, title: path || "" }),
    el("p", { textContent: help }),
    el("div", { className: "row" }, ...(path ? [change] : []), find), pick);
}

function ingest(app) {
  const clips = app.data.inbox;
  const go = el("button", { className: "big", type: "button", disabled: !clips.length, textContent: clips.length ? `Projectify ${clips.length} clip(s)` : "The inbox is empty", onclick: () => app.send(PROJECTIFY) });
  const ask = (c) => [["What is this?", () => app.send(`What is in ${c}? Classify it and tell me which project it belongs to.`)]];
  const shoots = app.data.shoots.map((s) => el("button", { className: "ask", type: "button", onclick: () => app.review(s) }, `${s} review ↗`));
  $("#work").replaceChildren(
    ...(app.data.drive ? [] : [drive(app)]),  // first, while there is no store yet
    el("section", { className: "hero" },
      el("p", { className: "kick", textContent: "1 · Ingest · bronze" }),
      el("h2", { textContent: "Bring a shoot into projects" }),
      el("p", { textContent: "Drop clips anywhere on this page, or put them in the store's inbox (bronze/inbox) from your phone. Claude looks at every clip, groups them into one project per move with a goal, and asks before it moves anything. Sorted clips go to the project in bronze." }),
      el("div", { className: "row" }, go),
      ...(shoots.length ? [el("p", {}, "Check the picks of a shoot: ", ...shoots)] : []),
    ),
    ...(app.data.drive ? [drive(app)] : []),
    el("h2", { textContent: `Inbox: ${clips.length} raw clip(s)` }),
    grid(clips.map((c) => tile(app, c, ask(c))), "Drop clips anywhere on this page."),
  );
  return [["Annotate only", "Annotate the new clips in bronze/inbox/ as a shoot dated today, then tell me when the review is ready."]];
}

// Every project as a card: its cover if it has one, its edits and renders.
function overview(app) {
  const card = (p) => {
    const cover = p.out.find(isImage);
    return el("a", { className: "card", href: "#clips-" + p.name },
      cover ? player(app.backend, cover) : el("div", { className: "media" }, el("p", { className: "empty", textContent: "no cover yet" })),
      el("span", { className: "sticker " + p.stage, textContent: p.stage }),
      el("strong", { textContent: p.name }), el("small", { textContent: `${p.clips.length} clip(s) · ${p.silver.length} piece(s) · ${renders(p).length} version(s)` }));
  };
  $("#work").replaceChildren(el("h2", { textContent: `${app.data.projects.length} project(s)` }), grid(app.data.projects.map(card), "No projects yet: projectify the inbox first."));
  return [["Where are we?", "Give me a one-line status of every project: what is rendered, what is missing, what is next."]];
}

const button = (label, onclick, className = "ask") => el("button", { className, type: "button", textContent: label, onclick });

// A button that acts on the second press: removing a version can't be undone.
function twice(label, act) {
  const b = button(label, () => {
    if (b.dataset.armed) return act();
    Object.assign(b, { textContent: "Press again to remove" }).dataset.armed = "1";
    setTimeout(() => { delete b.dataset.armed; b.textContent = label; }, 3000);
  });
  return b;
}

// One project's Clips: the steps, how many segments are in effect for edits, each segment with its
// annotations and its time range to pick on the clip (trim.js), then its raw footage (bronze).
function project(app, p) {
  const ask = (c) => [["Annotate this", () => app.send(`Annotate ${c} for ${p.name}: propose its segments, label them from frames, and tag them with the project.`)]];
  const count = (test) => p.segments.filter(test).length;
  const inEffect = count((s) => s.verdict === "keep"), rejected = count((s) => s.verdict === "reject");
  const uncut = count((s) => s.verdict === "keep" && !s.cut), todo = p.segments.length - inEffect - rejected;
  const summary = [`${inEffect} kept: in effect for edits`, `${rejected} rejected`, `${todo} not reviewed`, ...(uncut ? [`${uncut} kept but not cut into silver yet`] : [])];
  const sameClip = (s) => p.segments.filter((o) => o.src === s.src && o !== s);
  $("#work").replaceChildren(
    el("div", { className: "row head" }, el("h2", { textContent: `${p.name}: ${p.segments.length} segment(s), ${p.silver.length} cut in silver` }),
      button("Cut silver", () => app.step("slice", [p.name], "Cutting the kept segments into silver…"))),
    el("section", { className: "steps" },
      el("p", { className: "summary", textContent: summary.join(" · ") }),
      el("ol", {},
        el("li", { textContent: "Watch: ▶ Play segment plays just its seconds; a press on the timeline moves the playhead." }),
        el("li", { textContent: "Pick the range: drag the two handles (or focus one and use ← →, Shift for whole seconds), or press Start here / End here at the playhead." }),
        el("li", { textContent: "Keep or reject it, then Save. Only kept segments are in effect: Claude's edits cut nothing else." }))),
    grid(p.segments.map((s) => segmentCard(app, s, sameClip(s), player)), "No segments yet: ask Claude to annotate the clips below."),
    el("h2", { textContent: `Raw footage (bronze): ${p.clips.length}` }),
    grid(p.clips.map((c) => tile(app, c, ask(c))), "No raw clips here."),
  );
  return [
    ["Annotate the clips", `Annotate the raw clips of ${p.name}, label every segment from frames and tag it with the project; then I'll check them here.`],
    ["Make the videos", `From the kept segments of ${p.name}, make its steps, hook and fail videos and check their frames.`],
  ];
}

// Edits (gold): every version of a project's edits, newest first, then its covers: each one a video or a
// thumbnail (an alternative cover), to share, give feedback on or remove.
function edits(app, p) {
  const acts = (f) => [
    button("Share with friends", () => app.promote(p, fileName(f))),
    button("Feedback…", () => app.draft(`About ${f}: `)),
    twice("Remove", () => app.step("drop", [p.name, fileName(f)], `Removing ${fileName(f)}…`)),
  ];
  const card = (f) => el("figure", { "data-wall": `${p.name}/${fileName(f)}` }, player(app.backend, f), el("figcaption", {}, fileName(f), el("small", { className: "kind", textContent: kind(f) }), el("div", {}, ...acts(f))));
  return el("section", { className: "pick" },
    el("h2", {}, el("a", { href: "#edits-" + p.name, textContent: p.name }), el("span", { className: "sticker " + p.stage, textContent: p.stage })),
    el("div", { className: "strip" }, ...renders(p).map(card), ...p.out.filter(isImage).map(card)));
}

// The versions friends see on the wall (app.onWall, from the wall itself), tagged in place: a redraw
// would stop a video that is playing.
const WALL = { ready: "On the wall", scheduled: "On the wall · scheduled", published: "On the wall · published" };
export function marks(app) {
  for (const figure of document.querySelectorAll("#work figure[data-wall]")) {
    const status = app.onWall?.get(figure.dataset.wall), tag = figure.querySelector(".tag.wall");
    if (!status) tag?.remove();
    else if (tag) tag.textContent = WALL[status] || WALL.ready;
    else figure.querySelector(".kind").after(el("strong", { className: "tag wall", textContent: WALL[status] || WALL.ready }));
  }
}

function gold(app, p) {
  const shown = p ? [p] : app.data.projects.filter((x) => renders(x).length);
  $("#work").replaceChildren(
    el("section", { className: "hero" },
      el("p", { className: "kick", textContent: "3 · Edits · gold" }),
      el("h2", { textContent: "Every version of every edit" }),
      el("p", { textContent: "Tell Claude what to make; each render is a new version here. Share the good ones with friends, remove the ones you don't need." })),
    ...(shown.length ? shown.map((x) => edits(app, x)) : [el("p", { className: "empty", textContent: "No versions yet: tell Claude what to make." })]),
  );
  marks(app);
  const name = p ? p.name : "each project";
  return [
    ["Render next version", `Render the next version of ${name} and check its frames.`],
    ["Make a cover", `Make the Instagram cover for ${name}.`],
    ["Which is best?", `For ${name}, tell me which version is best and why, in one line each.`],
  ];
}

// Jobs: the platform's history, from the shared Drive, so every account sees what ran and how it ended.
// Archive: copy layers, picked by project or shoot date, into a named archive; remove only on a second press.
function archiving(app) {
  const field = (label, input) => el("label", {}, label, input);
  const name = el("input", { value: "A", "aria-label": "Archive name", size: 6 });
  const layer = el("select", { "aria-label": "Layer" }, ...["all", "bronze", "silver", "gold"].map((l) => el("option", { value: l, textContent: l })));
  const project = el("select", { "aria-label": "Project" }, el("option", { value: "", textContent: "every project" }), ...app.data.projects.map((p) => el("option", { value: p.name, textContent: p.name })));
  const from = el("input", { placeholder: "261201", "aria-label": "From shoot date", size: 7 }), to = el("input", { placeholder: "261231", "aria-label": "To shoot date", size: 7 });
  const picks = (...more) => {
    const days = from.value || to.value ? [`${from.value.trim() || "000000"}-${to.value.trim() || "999999"}`] : [];
    return [name.value.trim(), layer.value, ...(project.value ? [project.value] : []), ...days, ...more];
  };
  const kept = app.data.archives?.length ? `In the store: ${app.data.archives.join(", ")}.` : "No archive yet.";
  return el("section", { className: "archive" },
    el("p", { className: "kick", textContent: "Archive" }),
    el("h3", { textContent: "Store finished work in a named archive" }),
    el("p", { textContent: `Copies are checked file by file. ${kept}` }),
    el("div", { className: "row" }, field("Name", name), field("Layer", layer), field("Project", project), field("Shot from", from), field("to", to)),
    el("div", { className: "row" },
      button("Preview", () => app.step("archive", picks("plan"), "Counting what the archive would hold…")),
      button("Archive a copy", () => app.step("archive", picks(), "Archiving…")),
      twice("Archive and remove from the layer", () => app.step("archive", picks("remove"), "Archiving, then removing the checked copies from the layer…"))));
}

function history(app) {
  const row = (j) => el("tr", { className: j.status },
    ...[j.started?.replace("T", " "), j.job, (j.args || []).join(" "), j.who, j.status, `${j.seconds}s`, j.output].map((t) => el("td", { textContent: String(t ?? "") })));
  $("#work").replaceChildren(
    el("section", { className: "hero" }, el("p", { className: "kick", textContent: "Jobs · history" }), el("h2", { textContent: "What ran, and how it ended" }),
      el("p", { textContent: "Every step from the app or from Claude: sorting into bronze, cutting silver, renders, shares, removals and archives. It lives in the store, so everyone sees the same list." })),
    archiving(app),
    app.data.jobs?.length
      ? el("div", { className: "scroll" }, el("table", { className: "jobs" }, el("tr", {}, ...["When", "Job", "For", "Who", "Status", "Took", "Output"].map((t) => el("th", { textContent: t }))), ...app.data.jobs.map(row)))
      : el("p", { className: "empty", textContent: "No jobs yet." }),
  );
  return [["What happened?", "Summarise the last jobs in the history: what was done, what failed and why."]];
}

export function draw(app) {
  tabs(app);
  if (app.page === "share") return app.shareView();
  nav(app);
  const p = app.data.projects.find((x) => x.name === app.project);
  const pages = { ingest: () => ingest(app), edits: () => gold(app, p), jobs: () => history(app), clips: () => (p ? project(app, p) : overview(app)) };
  let suggestions = [];
  try {
    suggestions = pages[app.page]();
  } catch (error) {  // never leave the last tab's page standing under another tab's name
    $("#work").replaceChildren(alertBox("This page couldn't be shown", `${error.message}. Try Back, or tell Claude what you opened.`));
  }
  $("#chips").replaceChildren(...suggestions.map(([label, text]) => el("button", { type: "button", textContent: label, onclick: () => app.send(text) })));
}
