// What the studio shows: the footage and video list, the chosen view's tiles, and suggested asks.
// `app` is the studio's state and actions (studio.js); these functions only draw it.
import { $, el, fileName } from "./dom.js";

const isImage = (path) => /\.(jpe?g|png)$/i.test(path);

// A render, clip or cover. Where every video costs memory (the desktop app), it loads on a click.
export function player(backend, path) {
  const box = el("div", { className: "media" });
  const show = async (autoplay) => {
    const src = await backend.media(path);
    if (!src) return box.replaceChildren(el("p", { className: "empty", textContent: "Too large to play here." }));
    box.replaceChildren(isImage(path)
      ? el("img", { src, alt: fileName(path) })
      : el("video", { src, controls: true, preload: "metadata", playsInline: true, autoplay }));
  };
  if (backend.onDemand && !isImage(path)) {
    box.append(el("button", { className: "load", type: "button", textContent: "▶ Play", onclick: () => show(true) }));
  } else show(false);
  return box;
}

function tile(app, path, asks, note = "") {
  const buttons = asks.map(([label, onclick]) => el("button", { className: "ask", type: "button", textContent: label, onclick }));
  const tag = note ? [el("strong", { className: "tag", textContent: note })] : [];
  return el("figure", {}, player(app.backend, path), el("figcaption", {}, fileName(path), ...tag, el("div", {}, ...buttons)));
}

const grid = (tiles, empty) => (tiles.length ? el("div", { className: "grid" }, ...tiles) : el("p", { className: "empty", textContent: empty }));

// The two pages: Start (bring the inbox into projects) and Projects (every video, one at a time).
function tabs(app) {
  const tab = (page, label) => el("a", { href: "#" + page, "aria-current": String(app.page === page) }, label);
  $("#tabs").replaceChildren(tab("start", "1 · Start"), tab("projects", "2 · Projects"));
  document.body.dataset.page = app.page;
}

const renders = (p) => p.out.filter((f) => !isImage(f));

function nav(app) {
  const item = (p) => el("a", { href: "#project-" + p.name, "aria-current": String(app.project === p.name) }, p.name, el("small", { textContent: String(renders(p).length) }));
  $("#nav").replaceChildren(el("a", { href: "#projects", "aria-current": String(!app.project) }, "All projects"), el("h2", { textContent: "Projects" }), ...app.data.projects.map(item));
}

// What the Projectify button asks: Claude groups the inbox by the video each clip serves, then waits.
const PROJECTIFY = `Projectify the inbox. Look at frames of every clip in in/ and say what each shows and whether the take is usable.
Group the usable clips by the video they are for: an existing project in projects/, or a new one named by the shoot date and the move (e.g. 261218-meia-lua-de-frente).
For each group give its goal: the video type (sequence or educational) and what the video should show or teach.
Annotate the clips as a shoot dated today, tagging every segment with its project.
Then show me the groups as a short list and wait: run \`touro-shorts sort\` only after I say OK.`;

function start(app) {
  const clips = app.data.inbox;
  const go = el("button", { className: "big", type: "button", disabled: !clips.length, textContent: clips.length ? `Projectify ${clips.length} clip(s)` : "The inbox is empty", onclick: () => app.send(PROJECTIFY) });
  const ask = (c) => [["What is this?", () => app.send(`What is in ${c}? Classify it and tell me which project it belongs to.`)]];
  const shoots = app.data.shoots.map((s) => el("button", { className: "ask", type: "button", onclick: () => app.review(s) }, `${s} review ↗`));
  $("#work").replaceChildren(
    el("section", { className: "hero" },
      el("h2", { textContent: "Bring the inbox into projects" }),
      el("p", { textContent: "Claude looks at every new clip, says what it shows, groups the clips by the video they are for and gives each group a goal. It asks before it moves anything." }),
      go,
      ...(shoots.length ? [el("p", {}, "Check the picks of a shoot: ", ...shoots)] : []),
    ),
    el("h2", { textContent: `Inbox: ${clips.length} raw clip(s)` }),
    grid(clips.map((c) => tile(app, c, ask(c))), "Drop clips anywhere on this page."),
  );
  return [["Annotate only", "Annotate the new clips in in/ as a shoot dated today, then tell me when the review is ready."]];
}

// Every project as a card: its cover if it has one, its edits and renders.
function overview(app) {
  const card = (p) => {
    const cover = p.out.find(isImage);
    return el("a", { className: "card", href: "#project-" + p.name },
      cover ? player(app.backend, cover) : el("div", { className: "media" }, el("p", { className: "empty", textContent: "no cover yet" })),
      el("strong", { textContent: p.name }), el("small", { textContent: `${p.edits.length} edit(s) · ${renders(p).length} render(s)` }));
  };
  $("#work").replaceChildren(el("h2", { textContent: `${app.data.projects.length} project(s)` }), grid(app.data.projects.map(card), "No projects yet: projectify the inbox first."));
  return [["Where are we?", "Give me a one-line status of every project: what is rendered, what is missing, what is next."]];
}

function project(app, p) {
  const covers = p.out.filter(isImage);
  const shared = (f) => (p.gold || []).includes(fileName(f));
  const asks = (f) => [
    ["Feedback…", () => app.draft(`About ${f}: `)],
    ["Keep this one", () => app.send(`Keep ${f} and delete the other versions of that edit. Tell me which files that deletes before you do it.`)],
    ...(shared(f) ? [] : [["Share in gold", () => app.send(`Share ${f} with friends: push ${p.name} to silver and promote ${fileName(f)} to gold.`)]]),
  ];
  $("#work").replaceChildren(
    el("h2", { textContent: `${p.name}: ${renders(p).length} render(s), newest first` }),
    grid(renders(p).map((f) => tile(app, f, asks(f), shared(f) ? "in gold" : "")), "No renders yet."),
    ...(covers.length ? [el("h2", { textContent: "Covers" }), grid(covers.map((c) => tile(app, c, [])), "")] : []),
  );
  return [
    ["Render next version", `Render the next version of ${p.name} and check its frames.`],
    ["Make a cover", `Make the Instagram cover for ${p.name}.`],
    ["What's wrong with it?", `Watch the latest ${p.name} render frame by frame and tell me any mistakes.`],
  ];
}

export function draw(app) {
  tabs(app);
  nav(app);
  const p = app.data.projects.find((x) => x.name === app.project);
  const suggestions = app.page === "start" ? start(app) : p ? project(app, p) : overview(app);
  $("#chips").replaceChildren(...suggestions.map(([label, text]) => el("button", { type: "button", textContent: label, onclick: () => app.send(text) })));
}
