// One segment of silver in the Clips tab: what Claude saw in it (its annotations), whether it is in effect
// for the edits Claude makes, and its time range picked on the clip itself, with two handles on a timeline
// and the video to preview it. A change is a draft until Save; the card says what the save did.
import { el, fileName } from "./dom.js";

const MARGIN = 5;  // seconds of the clip shown on each side of the segment, so it can grow
const MIN_LENGTH = 0.3;  // the shortest segment, as on the review page
const NUDGE = 0.1, JUMP = 1;  // arrow keys move a handle a tenth of a second, with Shift a second
const LABELS = { "": "not labelled", count: "finger count", move: "move", fail: "fail", reaction: "reaction", fun: "fun to camera", talk: "talk", rest: "rest" };
const QUALITY = ["", "poor", "weak", "ok", "good", "best"];

const tenth = (x) => Math.round(x * 10) / 10;
const secs = (x) => `${Number(x).toFixed(1)} s`;
const same = (a, b) => Math.abs(a - b) < 0.005;

// Whether the segment counts for later edits: Claude's edits cut only inside kept segments
// (annotations.cut_problems); silver holds a small copy of each kept one to scrub.
export function effect(s) {
  if (s.verdict === "keep" && !s.project) return ["warn", "Kept, but tagged with no project", "No project's edits will find it: tag it on the review page."];
  if (s.verdict === "keep" && s.cut) return ["on", "In effect for edits", "Kept and cut into silver: Claude's edits may use these seconds."];
  if (s.verdict === "keep") return ["warn", "Kept, not cut into silver yet", "Edits may use it; press Save or Cut silver to cut its copy."];
  if (s.verdict === "reject") return ["off", "Rejected", "Claude's edits never use it."];
  return ["new", "Not reviewed yet", "Claude's edits don't use it until you keep it."];
}

// Everything the annotation says about the take, so a user can name it when they talk to Claude.
export function notes(s) {
  const chip = (text, title = "", className = "") => el("li", { className, textContent: text, title });
  const flags = [s.flags].flat().filter(Boolean);
  const items = [
    ...(s.move ? [chip(s.move, "Move")] : []),
    ...(s.label === "count" && s.count != null ? [chip(`shows ${s.count}`, "Finger count")] : []),
    ...(s.project ? [chip(s.project, "Project")] : [chip("no project", "Project", "warn")]),
    ...(s.score ? [chip(`${"★".repeat(s.score)} ${QUALITY[s.score]}`, "Your rating")] : []),
    ...(s.estimate && !s.score ? [chip(`Claude: ${s.estimate}★ ${QUALITY[s.estimate]}`, "Claude's guess of the take")] : []),
    ...(s.suggest ? [chip(`Claude suggests ${s.suggest}`, "From the lessons", s.suggest)] : []),
    ...flags.map((f) => chip(`⚑ ${f}`, "A lesson this take matches", "flag")),
  ];
  const said = [["Note", s.note], ["Why rejected", s.reason]].filter(([, t]) => t);
  return el("div", { className: "notes" },
    el("ul", { className: "chips", "aria-label": "Annotations" }, ...items),
    ...said.map(([k, t]) => el("p", {}, el("b", { textContent: `${k}: ` }), t)));
}

// What the user says the segment shows: its label and free tags, from the shared list (tags.json in
// the repository) or new, as typed. Each change is saved at once and the card says what was saved.
function tagger(app, s, report) {
  const save = (label, tags, doing) => async () => {
    const { ok, text, busy } = await app.step("tag", [s.shoot, s.index, label, tags.join(","), s.seen], doing);
    if (!busy) report(ok, text);
  };
  const tags = s.tags || [];
  const known = (app.data.tags || []).filter((t) => !tags.includes(t.tag));
  const label = el("select", { "aria-label": "What it shows" }, ...Object.entries(LABELS).map(([v, t]) => el("option", { value: v, textContent: t, selected: (s.label ?? "") === v })));
  label.onchange = () => save(label.value, tags, `Labelling it ${LABELS[label.value]}…`)();
  const list = `tags-${s.shoot}-${s.index}`;
  const field = el("input", { placeholder: "Add a tag", "aria-label": "New tag", size: 14 });
  field.setAttribute("list", list);  // a read-only property: only the attribute links the suggestions
  const add = () => {
    const name = field.value.trim();
    if (name) save(label.value, [...tags, name], `Tagging it ${name}…`)();
  };
  field.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); add(); } };
  const chips = tags.map((t) => el("li", { className: "tag", title: (app.data.tags || []).find((k) => k.tag === t)?.meaning || "" }, `#${t}`,
    el("button", { type: "button", className: "untag", textContent: "×", "aria-label": `Remove the tag ${t}`, onclick: save(label.value, tags.filter((x) => x !== t), `Removing the tag ${t}…`) })));
  return el("div", { className: "tagger" },
    el("div", { className: "row" }, label, el("ul", { className: "chips", "aria-label": "Tags" }, ...chips)),
    el("div", { className: "row" }, field, el("datalist", { id: list }, ...known.map((t) => el("option", { value: t.tag, label: t.meaning }))),
      el("button", { type: "button", className: "ask", textContent: "Add tag", onclick: add })));
}

// The time range on the clip: a window of it as a track, the segment as a band between two handles,
// the other segments of the clip as marks, and a playhead that follows the video. Pointer or keys.
function picker(draft, others, video, changed) {
  const band = el("div", { className: "band" });
  const head = el("div", { className: "playhead", hidden: true });
  const handle = (edge, label) => el("button", { type: "button", className: `handle ${edge}`, role: "slider", "aria-label": label });
  const lo = handle("start", "Start of the segment"), hi = handle("end", "End of the segment");
  const marks = el("div", { className: "marks" }), ticks = el("div", { className: "ticks" });
  const track = el("div", { className: "track" }, marks, band, head, lo, hi);
  const view = { min: 0, max: 1 };
  const length = () => (video()?.duration > 0 ? video().duration : Infinity);
  const at = (t) => `${((t - view.min) / (view.max - view.min)) * 100}%`;
  const fit = () => {  // centre the window on the segment again
    view.min = Math.max(0, draft.start - MARGIN);
    view.max = Math.min(length(), draft.end + MARGIN);
    if (!isFinite(view.max)) view.max = draft.end + MARGIN;
    paint();
  };
  const paint = () => {
    band.style.left = at(draft.start);
    band.style.width = `calc(${at(draft.end)} - ${at(draft.start)})`;
    for (const [h, t] of [[lo, draft.start], [hi, draft.end]]) {
      h.style.left = at(t);
      Object.assign(h.dataset, { t: t.toFixed(1) });
      h.setAttribute("aria-valuemin", String(view.min.toFixed(1)));
      h.setAttribute("aria-valuemax", String(view.max.toFixed(1)));
      h.setAttribute("aria-valuenow", t.toFixed(1));
      h.setAttribute("aria-valuetext", secs(t));
    }
    marks.replaceChildren(...others.filter((o) => o.end > view.min && o.start < view.max).map((o) =>
      el("span", { className: `mark ${o.verdict || "new"}`, title: `${o.label || "segment"} ${secs(o.start)}–${secs(o.end)}`, style: `left:${at(Math.max(o.start, view.min))};width:calc(${at(Math.min(o.end, view.max))} - ${at(Math.max(o.start, view.min))})` })));
    const every = view.max - view.min > 20 ? 5 : 1;
    const first = Math.ceil(view.min / every) * every;
    ticks.replaceChildren(...Array.from({ length: Math.floor((view.max - first) / every) + 1 }, (_, i) => first + i * every)
      .map((t) => el("span", { textContent: `${t}s`, style: `left:${at(t)}` })));
    const v = video();
    head.hidden = !v;
    if (v) head.style.left = at(Math.min(Math.max(v.currentTime, view.min), view.max));
  };
  const set = (edge, t, { seek = true, typed = false } = {}) => {  // typed: as the user wrote it, checked on Save
    t = typed ? Math.round(t * 100) / 100 : tenth(Math.min(Math.max(t, 0), length()));
    draft[edge] = typed ? t : edge === "start" ? Math.min(t, tenth(draft.end - MIN_LENGTH)) : Math.max(t, tenth(draft.start + MIN_LENGTH));
    const v = video();
    if (v && seek) { v.pause(); v.currentTime = draft[edge]; }  // the frame under the handle
    paint();
    changed();
  };
  const time = (e) => view.min + ((e.clientX - track.getBoundingClientRect().left) / track.clientWidth) * (view.max - view.min);
  for (const [h, edge] of [[lo, "start"], [hi, "end"]]) {
    h.onpointerdown = (e) => {
      e.preventDefault();
      h.focus();
      h.setPointerCapture?.(e.pointerId);
      h.onpointermove = (m) => set(edge, time(m));
      h.onpointerup = h.onpointercancel = () => { h.onpointermove = null; fit(); };
    };
    h.onkeydown = (e) => {
      const step = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -JUMP / NUDGE, PageUp: JUMP / NUDGE }[e.key];
      if (!step) return;
      e.preventDefault();
      set(edge, draft[edge] + step * (e.shiftKey ? JUMP : NUDGE));
    };
    h.onkeyup = (e) => { if (e.key.startsWith("Page") || e.key.startsWith("Arrow")) fit(); };
  }
  track.onpointerdown = (e) => {  // a press on the track moves the playhead there
    if (e.target.classList.contains("handle")) return;
    const v = video();
    if (v) { v.pause(); v.currentTime = Math.max(0, time(e)); }
  };
  fit();
  return { box: el("div", { className: "picker" }, track, ticks), fit, paint, set };
}

// The card. `app` gives step(), the drafts kept across redraws (app.drafts) and what each save said (app.saved).
export function segmentCard(app, s, others, player) {
  const key = `${s.shoot}#${s.index}#${s.src}`;  // where it is: its times may change under a draft
  const kept = app.drafts.get(key);
  const draft = kept || { start: s.start, end: s.end, verdict: s.verdict || null, base: s.seen };
  const moved = kept && kept.base !== s.seen;  // changed elsewhere since this draft began
  const media = player(app.backend, s.src, s.start);
  const video = () => media.querySelector("video");
  const dirty = () => !same(draft.start, s.start) || !same(draft.end, s.end) || draft.verdict !== (s.verdict || null);

  const num = (edge, label) => el("input", { type: "number", step: "0.1", min: "0", value: String(draft[edge]), "aria-label": label });
  const start = num("start", "Start (seconds)"), end = num("end", "End (seconds)");
  const long = el("span", { className: "long" });
  const verdicts = ["keep", "reject"].map((v) => el("button", { type: "button", className: `verdict ${v}`, textContent: v === "keep" ? "Keep" : "Reject", "aria-pressed": "false", onclick: () => { draft.verdict = v; changed(); } }));
  const save = el("button", { type: "button", className: "ask save", textContent: "Save" });
  const undo = el("button", { type: "button", className: "ask", textContent: "Undo changes", onclick: () => { Object.assign(draft, { start: s.start, end: s.end, verdict: s.verdict || null, base: s.seen }); pick.fit(); changed(); } });
  const told = app.saved.get(key);
  const result = el("p", { className: "result" + (told && !told.ok ? " failed" : ""), role: "status", "aria-live": "polite", textContent: told ? told.text : "" });

  const card = el("figure", { className: "segment " + (s.verdict || "new") });
  let ready = false;  // the first draw shows what the last save said; a change after it starts anew
  const changed = () => {
    start.value = String(draft.start);
    end.value = String(draft.end);
    long.textContent = `${secs(draft.end - draft.start)} long`;
    for (const b of verdicts) b.setAttribute("aria-pressed", String(b.classList.contains(draft.verdict)));
    const open = dirty();
    if (open) app.drafts.set(key, draft); else app.drafts.delete(key);
    card.toggleAttribute("data-dirty", open);  // the page doesn't redraw under an unsaved change
    const wrong = draft.start < 0 ? "The start can't be below 0 s." : draft.end <= draft.start ? `The end (${secs(draft.end)}) must come after the start (${secs(draft.start)}).` : "";
    save.disabled = !open || !draft.verdict || Boolean(wrong);
    save.textContent = !draft.verdict ? "Keep or reject first" : open ? "Save" : "Saved";
    undo.hidden = !open;
    if (ready && told && !told.ok) app.saved.delete(key);  // a new try: the old failure no longer stands
    if (wrong) result.className = "result failed", result.textContent = `${wrong} Fix it to save.`;
    else if (open) result.className = "result", result.textContent = `Not saved yet: ${secs(draft.start)}–${secs(draft.end)} ${draft.verdict || ""} (saved: ${secs(s.start)}–${secs(s.end)} ${s.verdict || "not reviewed"})`;
    pick.paint();
  };
  const pick = picker(draft, others, video, () => changed());
  start.onchange = () => pick.set("start", parseFloat(start.value) || 0, { typed: true });
  end.onchange = () => pick.set("end", parseFloat(end.value) || 0, { typed: true });

  const here = (edge) => async () => { await media.load(); pick.set(edge, video()?.currentTime ?? draft[edge], { seek: false }); };
  let stopAt = null;
  const play = el("button", { type: "button", className: "ask", textContent: "▶ Play segment", onclick: async () => {
    await media.load();
    const v = video();
    if (!v) return;
    v.currentTime = draft.start;
    stopAt = draft.end;
    v.play().catch(() => {});
  } });
  const watch = () => {  // the playhead follows; a segment played on its own stops at its end
    const v = video();
    if (!v || v.dataset.watched) return;
    v.dataset.watched = "1";
    v.addEventListener("loadedmetadata", () => pick.fit());
    v.addEventListener("timeupdate", () => {
      if (stopAt !== null && v.currentTime >= stopAt) { v.pause(); v.currentTime = stopAt; stopAt = null; }
      pick.paint();
    });
    v.addEventListener("seeking", () => pick.paint());
  };
  new MutationObserver(watch).observe(media, { childList: true, subtree: true });

  function report(ok, text) {  // what a step on this segment did, shown on the card after the redraw
    const line = text.trim().split("\n").pop() || "it stopped without saying why";
    const when = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    app.saved.set(key, { ok, text: ok ? `✓ ${when}: ${line}` : `Not saved (${when}): ${line}` });
    app.redraw();
  }
  save.onclick = async () => {
    const args = [s.shoot, s.index, draft.start, draft.end, draft.verdict, moved ? s.seen : draft.base];  // after a warning: theirs, knowingly
    save.disabled = true;
    save.textContent = "Saving…";
    result.className = "result", result.textContent = "Saving, then cutting silver…";
    const { ok, text, busy } = await app.step("segment", args, `Saving ${fileName(s.src)} ${draft.start}–${draft.end} s and cutting silver…`);
    if (busy) return changed();
    if (ok) app.drafts.delete(key);
    report(ok, text);
  };

  const [state, title, why] = effect(s);
  const what = [s.label && LABELS[s.label], s.move].filter(Boolean).join(" · ") || fileName(s.src);
  card.append(media, el("figcaption", {},
    el("div", { className: "row top" }, el("strong", { textContent: what }), el("span", { className: `effect ${state}`, textContent: title, title: why })),
    el("small", { textContent: `${fileName(s.src)} · ${secs(s.start)}–${secs(s.end)} · shoot ${s.shoot}, segment ${s.index + 1}` }),
    tagger(app, s, report),
    notes(s),
    pick.box,
    el("div", { className: "row secs" }, start, "→", end, long, button("Start here", here("start")), button("End here", here("end")), play),
    el("div", { className: "row" }, ...verdicts, save, undo),
    el("p", { className: "why", textContent: why }),
    result));
  changed();
  ready = true;
  const now = `${secs(s.start)}–${secs(s.end)} ${s.verdict || "not reviewed"}`;
  const warn = moved ? ` It was changed elsewhere to ${now} since you started: your change is kept here, unsaved. Save puts yours in place; Undo changes takes the new one.` : "";
  if (told || moved) {  // what the last save of this segment did, until the next change
    result.textContent = told?.ok ? told.text : `${told ? told.text : "Not saved."}${warn || " Your change is still here: fix it and save again."}`;
    result.className = "result " + (told?.ok ? "ok" : "failed");
  }
  return card;
}

const button = (label, onclick) => el("button", { type: "button", className: "ask", textContent: label, onclick });
