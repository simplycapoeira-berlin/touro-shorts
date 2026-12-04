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

function tile(app, path, asks) {
  const buttons = asks.map(([label, onclick]) => el("button", { className: "ask", type: "button", textContent: label, onclick }));
  return el("figure", {}, player(app.backend, path), el("figcaption", {}, fileName(path), el("div", {}, ...buttons)));
}

const grid = (tiles, empty) => (tiles.length ? el("div", { className: "grid" }, ...tiles) : el("p", { className: "empty", textContent: empty }));

function nav(app) {
  const item = (view, label, count) => el("button", { type: "button", "aria-current": String(app.view === view), onclick: () => app.select(view) }, label, el("small", { textContent: String(count) }));
  const renders = (p) => p.out.filter((f) => !isImage(f)).length;
  $("#nav").replaceChildren(
    el("h2", { textContent: "Footage" }), item("inbox", "Inbox", app.data.inbox.length),
    el("h2", { textContent: "Shoots to review" }),
    ...app.data.shoots.map((s) => el("button", { type: "button", onclick: () => app.review(s) }, s, el("small", { textContent: "review ↗" }))),
    el("h2", { textContent: "Videos" }), ...app.data.projects.map((p) => item(p.name, p.name, renders(p))),
  );
}

function inbox(app) {
  const clips = app.data.inbox;
  const ask = (c) => [["What is this?", () => app.send(`What is in ${c}? Classify it and tell me what you'd make from it.`)]];
  $("#work").replaceChildren(el("h2", { textContent: `Inbox: ${clips.length} raw clip(s)` }), grid(clips.map((c) => tile(app, c, ask(c))), "Empty. Drop clips anywhere on this page."));
  return [
    ["What's new?", "Look at the new clips in in/: what does each one show, which are usable, and what videos would you make from them?"],
    ["Annotate them", "Annotate the new clips in in/ as a shoot dated today, then tell me when the review is ready."],
  ];
}

function project(app, p) {
  const renders = p.out.filter((f) => !isImage(f)), covers = p.out.filter(isImage);
  const asks = (f) => [
    ["Feedback…", () => app.draft(`About ${f}: `)],
    ["Keep this one", () => app.send(`Keep ${f} and delete the other versions of that edit. Tell me which files that deletes before you do it.`)],
  ];
  $("#work").replaceChildren(
    el("h2", { textContent: `${p.name}: ${renders.length} render(s), newest first` }),
    grid(renders.map((f) => tile(app, f, asks(f))), "No renders yet."),
    ...(covers.length ? [el("h2", { textContent: "Covers" }), grid(covers.map((c) => tile(app, c, [])), "")] : []),
  );
  return [
    ["Render next version", `Render the next version of ${p.name} and check its frames.`],
    ["Make a cover", `Make the Instagram cover for ${p.name}.`],
    ["What's wrong with it?", `Watch the latest ${p.name} render frame by frame and tell me any mistakes.`],
  ];
}

export function draw(app) {
  nav(app);
  const p = app.data.projects.find((x) => x.name === app.view);
  const suggestions = p ? project(app, p) : inbox(app);
  $("#chips").replaceChildren(...suggestions.map(([label, text]) => el("button", { type: "button", textContent: label, onclick: () => app.send(text) })));
}
