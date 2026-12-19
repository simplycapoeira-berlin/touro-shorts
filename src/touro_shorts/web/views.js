// What the app shows in Ingest, Work and Pick: footage, projects, versions, and suggested asks (Share is share.js).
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

// The four stages, one per layer (PRODUCT.md). A friend's view of the shared app has only Share.
export const STAGES = [["ingest", "Ingest", "bronze"], ["work", "Work", "silver"], ["pick", "Pick", "into gold"], ["share", "Share", "gold"]];

function tabs(app) {
  const tab = ([page, label, layer], i) => el("a", { href: "#" + page, "aria-current": String(app.page === page) }, `${i + 1} · ${label}`, el("small", { textContent: layer }));
  $("#tabs").replaceChildren(...(app.friend ? [] : STAGES.map(tab)));
  document.body.dataset.page = app.page;
}

const renders = (p) => p.out.filter((f) => !isImage(f));

function nav(app) {
  const item = (p) => el("a", { href: "#work-" + p.name, "aria-current": String(app.project === p.name) }, p.name, el("small", { className: "stage " + p.stage, textContent: p.stage }));
  $("#nav").replaceChildren(el("a", { href: "#work", "aria-current": String(!app.project) }, "All projects"), el("h2", { textContent: "Projects" }), ...app.data.projects.map(item));
}

// What the Projectify button asks: Claude groups the inbox by the video each clip serves, then waits.
const PROJECTIFY = `Projectify the inbox. Look at frames of every clip in in/ and say what each shows and whether the take is usable.
Group the usable clips by the video they are for: an existing project in projects/, or a new one named by the shoot date and the move (e.g. 261218-meia-lua-de-frente).
For each group give its goal: the video type (sequence or educational) and what the video should show or teach.
Annotate the clips as a shoot dated today, tagging every segment with its project.
Then show me the groups as a short list and wait: run \`touro-shorts sort\` only after I say OK.`;

function ingest(app) {
  const clips = app.data.inbox, phone = app.data.phone || [];
  const go = el("button", { className: "big", type: "button", disabled: !clips.length, textContent: clips.length ? `Projectify ${clips.length} clip(s)` : "The inbox is empty", onclick: () => app.send(PROJECTIFY) });
  const fetch = el("button", { className: "big ghost", type: "button", textContent: `Bring ${phone.length} clip(s) from the Drive inbox`, onclick: () => app.step("collect", [], "Copying the phone's clips into the inbox…") });
  const ask = (c) => [["What is this?", () => app.send(`What is in ${c}? Classify it and tell me which project it belongs to.`)]];
  const shoots = app.data.shoots.map((s) => el("button", { className: "ask", type: "button", onclick: () => app.review(s) }, `${s} review ↗`));
  $("#work").replaceChildren(
    el("section", { className: "hero" },
      el("p", { className: "kick", textContent: "1 · Ingest · bronze" }),
      el("h2", { textContent: "Bring a shoot into projects" }),
      el("p", { textContent: "Drop clips anywhere on this page, or put them in the Drive inbox (bronze/inbox) from your phone. Claude looks at every clip, groups them into one project per move with a goal, and asks before it moves anything. Sorted clips go to bronze." }),
      el("div", { className: "row" }, go, ...(phone.length ? [fetch] : [])),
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
    return el("a", { className: "card", href: "#work-" + p.name },
      cover ? player(app.backend, cover) : el("div", { className: "media" }, el("p", { className: "empty", textContent: "no cover yet" })),
      el("span", { className: "sticker " + p.stage, textContent: p.stage }),
      el("strong", { textContent: p.name }), el("small", { textContent: `${p.clips.length} clip(s) · ${renders(p).length} version(s)` }));
  };
  $("#work").replaceChildren(el("h2", { textContent: `${app.data.projects.length} project(s)` }), grid(app.data.projects.map(card), "No projects yet: projectify the inbox first."));
  return [["Where are we?", "Give me a one-line status of every project: what is rendered, what is missing, what is next."]];
}

const shared = (p, f) => p.gold.includes(fileName(f));

// One project's Work: its raw clips (bronze) to pick parts from, then its versions (silver).
function project(app, p) {
  const covers = p.out.filter(isImage);
  const clip = (c) => [["Use part…", () => app.draft(`From ${c}, use `)], ["Not this one", () => app.send(`Don't use ${c} in ${p.name}: say what is wrong with it, and remember why.`)]];
  const asks = (f) => [
    ["Feedback…", () => app.draft(`About ${f}: `)],
    ["Keep this one", () => app.send(`Keep ${f} and delete the other versions of that edit. Tell me which files that deletes before you do it.`)],
  ];
  $("#work").replaceChildren(
    el("h2", { textContent: `${p.name}: ${renders(p).length} version(s), newest first` }),
    grid(renders(p).map((f) => tile(app, f, asks(f), shared(p, f) ? "in gold" : "")), "No versions yet: tell Claude what to make."),
    ...(covers.length ? [el("h2", { textContent: "Covers" }), grid(covers.map((c) => tile(app, c, [])), "")] : []),
    el("h2", { textContent: `Raw clips (bronze): ${p.clips.length}` }),
    grid(p.clips.map((c) => tile(app, c, clip(c))), "No raw clips here."),
  );
  return [
    ["Render next version", `Render the next version of ${p.name} and check its frames.`],
    ["Make a cover", `Make the Instagram cover for ${p.name}.`],
    ["What's wrong with it?", `Watch the latest ${p.name} render frame by frame and tell me any mistakes.`],
  ];
}

// Pick: every project's versions side by side; Promote is the only way into gold.
function pick(app) {
  const ready = app.data.projects.filter((p) => renders(p).length);
  const promote = (p, f) => (shared(p, f) ? [] : [["Promote to gold", () => app.promote(p, fileName(f))]]);
  const row = (p) => el("section", { className: "pick" },
    el("h2", {}, el("a", { href: "#work-" + p.name, textContent: p.name }), el("span", { className: "sticker " + p.stage, textContent: p.stage })),
    el("div", { className: "strip" }, ...renders(p).map((f) => tile(app, f, promote(p, f), shared(p, f) ? "in gold" : ""))));
  $("#work").replaceChildren(
    el("section", { className: "hero" },
      el("p", { className: "kick", textContent: "3 · Pick · into gold" }),
      el("h2", { textContent: "Promote the good ones" }),
      el("p", { textContent: "Compare each project's versions. Promote copies the video and its newest cover to gold, where friends download it from Share. Every other version stays in silver." })),
    ...(ready.length ? ready.map(row) : [el("p", { className: "empty", textContent: "No versions yet: make one in Work." })]),
  );
  return [["Which should I pick?", "For each project with more than one version, tell me which version you would promote and why, in one line each."]];
}

export function draw(app) {
  tabs(app);
  if (app.page === "share") return app.shareView();
  nav(app);
  const p = app.data.projects.find((x) => x.name === app.project);
  const suggestions = app.page === "ingest" ? ingest(app) : app.page === "pick" ? pick(app) : p ? project(app, p) : overview(app);
  $("#chips").replaceChildren(...suggestions.map(([label, text]) => el("button", { type: "button", textContent: label, onclick: () => app.send(text) })));
}
