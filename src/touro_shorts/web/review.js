// The review page: keep, reject, trim and tag every annotated segment; saved to the shoot's file.
import { $, el } from "./dom.js";

const LABELS = {"": "not labelled", count: "finger count", move: "move", fail: "fail", reaction: "reaction", fun: "fun to camera", talk: "talk", rest: "rest"};
const VERDICTS = {all: "all", todo: "to review", keep: "kept", reject: "rejected"};
const QUALITY = ["", "poor", "weak", "ok", "good", "best"];
const MARGIN = 5, MIN_LENGTH = 0.3;  // the trim bar shows 5 s of the clip on each side, so a segment can grow
let state, filter = {project: "all", label: "all", verdict: "all", clip: "all", order: "clip"};

const name = src => src.split("/").pop().replace(/\.\w+$/, "");
const t = x => Number(x).toFixed(1);
const today = () => new Date().toISOString().slice(0, 10);

async function load() {
  try {
    state = await (await fetch("/data", {cache: "no-store"})).json();
  } catch {
    return status("Can't reach the review server: is touro-shorts review still running?", true);
  }
  $("#shoot").textContent = state.annotations.shoot;
  status("All changes saved");
  chips();
  draw();
}

// Saving: every change is sent after a short pause, one request at a time, so saves never overtake each other.
let pending, sending = Promise.resolve();
function status(text, error = false) {
  $("#saved").textContent = text.length > 120 ? text.slice(0, 120) + "…" : text;
  $("#saved").title = text;
  $("#saved").className = error ? "error" : "";
}
function save() {
  status("Saving…");
  clearTimeout(pending);
  pending = setTimeout(() => { sending = sending.then(send); }, 300);
  stats();
}
async function send() {
  try {
    const r = await fetch("/data", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(state)});
    if (r.ok) {
      state.version = (await r.json()).version;  // the next save is checked against this one
      status("All changes saved · " + new Date().toLocaleTimeString());
    } else status("Not saved: " + (await r.text()).split("\n")[0], true);
  } catch {
    status("Not saved: the review server is not reachable", true);
  }
}

function chips() {
  const group = (id, options, key) => {
    const bar = $("#" + id);
    for (const [value, text] of Object.entries(options)) {
      const b = el("button", {className: "chip", textContent: text, type: "button"});
      b.setAttribute("aria-pressed", filter[key] === value);
      b.onclick = () => { filter[key] = value; bar.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", c === b)); draw(); };
      bar.append(b);
    }
  };
  projectChips();
  group("labels", {all: "all", ...LABELS}, "label");
  group("verdicts", VERDICTS, "verdict");
  const clips = Object.fromEntries([...new Set(state.annotations.segments.map(s => s.src))].map(s => [s, name(s)]));
  group("clips", {all: "all", ...clips}, "clip");
  group("order", {clip: "clip order", best: "best first", unrated: "not rated first"}, "order");
}

// Projects: the video each segment is for. Known = the store's projects plus every tag in use.
function projectChips() {
  const known = [...new Set([...state.projects, ...state.annotations.segments.map(s => s.project).filter(Boolean)])].sort();
  $("#project-names").replaceChildren(...known.map(p => el("option", {value: p})));
  const bar = $("#projects");
  bar.querySelectorAll(".chip").forEach(c => c.remove());
  for (const [value, text] of Object.entries({all: "all", none: "no project", ...Object.fromEntries(known.map(p => [p, p]))})) {
    const b = el("button", {className: "chip", textContent: text, type: "button"});
    b.setAttribute("aria-pressed", filter.project === value);
    b.onclick = () => { filter.project = value; projectChips(); draw(); };
    bar.append(b);
  }
}

function project(s) {
  const input = el("input", {value: s.project ?? "", placeholder: "Project, e.g. queixada-com-martelo", "aria-label": "Project this take is for"});
  input.setAttribute("list", "project-names");
  input.onchange = () => {  // a project is a folder name: lower case, words joined by -
    const v = input.value.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    input.value = v;
    if (v) s.project = v; else delete s.project;
    save(); projectChips();
  };
  return input;
}

function stats() {
  const segs = state.annotations.segments;
  const n = v => segs.filter(s => (s.verdict ?? null) === v).length;
  $("#stats").innerHTML = `<b>${segs.length}</b> segments · <b>${n("keep")}</b> kept · <b>${n("reject")}</b> rejected · <b>${n(null)}</b> to review`;
  const judged = segs.filter(s => s.suggest && s.verdict);
  const agreed = judged.filter(s => s.suggest === s.verdict).length;
  $("#agree").innerHTML = judged.length ? `Claude's suggestions: <b>${agreed}/${judged.length}</b> agreed` : "";
  drawLessons();
}

function shown(s) {
  return (filter.project === "all" || (s.project ?? "none") === filter.project)
    && (filter.label === "all" || (s.label ?? "") === filter.label)
    && (filter.verdict === "all" || (filter.verdict === "todo" ? !s.verdict : s.verdict === filter.verdict))
    && (filter.clip === "all" || s.src === filter.clip);
}

// Videos load only near the screen, and a removed video lets go of its download at once: browsers allow
// only a few connections per site, and videos that keep theirs block every other video and every save.
const watch = new IntersectionObserver(entries => entries.forEach(e => { if (e.isIntersecting) attach(e.target); }), {rootMargin: "300px"});
const attach = video => { if (!video.getAttribute("src")) video.src = video.dataset.src; };
function release(video) {
  watch.unobserve(video);
  video.pause();
  video.removeAttribute("src");
  video.load();
}

function draw() {
  const grid = $("#grid");
  grid.querySelectorAll("video").forEach(release);
  const quality = s => s.score ?? s.estimate ?? 0;  // the user's score wins over Claude's estimate
  const segs = state.annotations.segments.filter(shown);
  if (filter.order === "best") segs.sort((a, b) => quality(b) - quality(a));
  if (filter.order === "unrated") segs.sort((a, b) => !!a.score - !!b.score);
  grid.replaceChildren(...segs.map(s => card(s)));
  if (!segs.length) grid.append(el("p", {className: "empty", textContent: "Nothing matches these filters."}));
  $("#shown").textContent = `Showing ${segs.length} of ${state.annotations.segments.length}`;
  const top = $("main").offsetTop - $("header").offsetHeight;  // new results start at the top of the grid
  if (window.scrollY > top) window.scrollTo({top});
  stats();
}

// One card changed: rebuild only that card, keeping its video (no reload, no lost scroll position).
function refresh(c, s) { c.replaceWith(card(s, c.querySelector(".player"))); }

function player(s) {
  const video = el("video", {muted: true, defaultMuted: true, playsInline: true, preload: "metadata"});
  video.dataset.src = `/clip/${encodeURIComponent(s.src)}`;
  const button = el("button", {type: "button", className: "play", "aria-label": "Play the segment"});
  const box = el("div", {className: "player paused"}, video, button);
  box.segment = s;
  const toggle = () => {
    attach(video);
    if (!video.paused) return video.pause();
    if (video.currentTime < s.start || video.currentTime >= s.end) video.currentTime = s.start;
    video.play().catch(() => {});
  };
  video.onclick = button.onclick = toggle;
  video.onplay = () => { box.classList.remove("paused"); button.setAttribute("aria-label", "Pause"); };
  video.onpause = () => { box.classList.add("paused"); button.setAttribute("aria-label", "Play the segment"); };
  video.onloadedmetadata = () => { video.currentTime = s.start; };  // show the segment's first frame
  video.ontimeupdate = () => { if (!video.paused && video.currentTime >= box.segment.end) video.currentTime = box.segment.start; };
  watch.observe(video);
  return box;
}

function card(s, box = player(s)) {
  const c = el("article", {className: "card " + (s.verdict ?? "")});
  const video = box.querySelector("video");
  const head = el("div", {className: "src"}, name(s.src), el("small", {textContent: `${t(s.start)}–${t(s.end)} s`}));
  const meta = el("div", {className: "meta"}, head);
  if (s.suggest) meta.append(el("div", {className: "suggest", textContent: `Claude suggests ${s.suggest}${s.flags?.length ? ": " + s.flags.join("; ") : ""}`}));

  const label = el("select", {"aria-label": "What it shows"});
  for (const [v, text] of Object.entries(LABELS)) label.append(el("option", {value: v, textContent: text, selected: (s.label ?? "") === v}));
  label.onchange = () => {
    s.label = label.value;
    if (s.label === "count") s.count ??= 1; else delete s.count;
    save(); refresh(c, s);
  };
  const row = el("div", {className: "row"}, label);
  if (s.label === "count") {
    const n = el("input", {type: "number", min: 1, max: 10, value: s.count ?? 1, "aria-label": "Number Touro shows"});
    n.onchange = () => { const v = parseInt(n.value, 10); if (v >= 1) { s.count = v; save(); } else n.value = s.count; };
    n.style.flex = "0 0 56px";
    row.append(n);
  }
  meta.append(row, project(s));
  if (s.label === "move" || s.label === "fail") meta.append(text(s, "move", "Which move"));
  if (s.label === "fun") meta.append(text(s, "move", "What they do, e.g. arms in an X"));
  meta.append(stars(s), slider(s, video, head.querySelector("small")));

  // the pressed button says what the take is now and that a second click undoes it
  const keep = el("button", {className: "keep", type: "button", textContent: s.verdict === "keep" ? "✓ Kept · undo" : "Keep"});
  const reject = el("button", {className: "reject", type: "button", textContent: s.verdict === "reject" ? "✗ Rejected · undo" : "Reject"});
  keep.setAttribute("aria-pressed", s.verdict === "keep");
  reject.setAttribute("aria-pressed", s.verdict === "reject");
  keep.onclick = () => verdict(c, s, "keep");
  reject.onclick = () => verdict(c, s, "reject");
  meta.append(el("div", {className: "row"}, keep, reject));

  if (s.verdict === "reject") {
    const reason = text(s, "reason", "Why? e.g. about to fall");
    const teach = el("input", {type: "checkbox", checked: lessonFor(s) >= 0});
    teach.onchange = () => { teach.checked ? learn(s) : unlearn(s); };
    meta.append(el("div", {className: "row"}, reason), el("label", {className: "teach"}, teach, "Avoid this in every shoot"));
  }
  meta.append(text(s, "note", "Directions for Claude", true));
  c.append(box, meta);
  c.dataset.example = example(s);
  return c;
}

function text(s, key, placeholder, area = false) {
  const input = el(area ? "textarea" : "input", {value: s[key] ?? "", placeholder, "aria-label": placeholder});
  input.oninput = () => { if (input.value.trim()) s[key] = input.value; else delete s[key]; if (key === "reason") relearn(s); save(); };
  return input;
}

function stars(s) {
  const row = el("div", {className: "stars", role: "radiogroup", "aria-label": "Take quality"});
  for (let n = 1; n <= 5; n++) {
    const b = el("button", {type: "button", textContent: "★", title: `${n}: ${QUALITY[n]} (click again to clear)`, className: n <= (s.score ?? 0) ? "on" : ""});
    b.setAttribute("role", "radio");
    b.setAttribute("aria-checked", s.score === n);
    b.setAttribute("aria-label", `${n} of 5: ${QUALITY[n]}`);
    b.onclick = () => { if (s.score === n) delete s.score; else s.score = n; save(); row.replaceWith(stars(s)); };
    row.append(b);
  }
  row.append(el("span", {className: "hint", textContent: s.score ? QUALITY[s.score] : s.estimate ? `Claude: ${s.estimate}★ ${QUALITY[s.estimate]}` : "not rated"}));
  return row;
}

function slider(s, video, times) {
  const box = el("div", {className: "trim"});
  const fill = el("div", {className: "fill"});
  const lo = el("input", {type: "range", step: 0.1, "aria-label": "Segment start (seconds)"});
  const hi = el("input", {type: "range", step: 0.1, "aria-label": "Segment end (seconds)"});
  const ends = el("div", {className: "ends"});
  const length = () => (video.duration > 0 ? video.duration : Infinity);
  const layout = () => {  // re-centre the bar's window on the segment
    const min = Math.max(0, s.start - MARGIN), max = Math.min(length(), s.end + MARGIN);
    for (const r of [lo, hi]) { r.min = min; r.max = max; }
    lo.value = s.start; hi.value = s.end;
    ends.replaceChildren(el("span", {textContent: t(min) + " s"}), el("span", {textContent: t(max) + " s"}));
    paint();
  };
  const paint = () => {
    const span = hi.max - lo.min, at = v => (v - lo.min) / span * 100;
    fill.style.left = at(s.start) + "%";
    fill.style.width = at(s.end) - at(s.start) + "%";
    times.textContent = `${t(s.start)}–${t(s.end)} s`;
  };
  const move = (input, edge) => () => {
    let v = Math.round(parseFloat(input.value) * 10) / 10;
    v = edge === "start" ? Math.min(v, s.end - MIN_LENGTH) : Math.max(v, s.start + MIN_LENGTH);
    input.value = s[edge] = v;
    attach(video);
    video.pause();
    video.currentTime = v;  // show the frame under the handle while dragging
    paint();
  };
  lo.oninput = move(lo, "start");
  hi.oninput = move(hi, "end");
  lo.onchange = hi.onchange = () => { save(); layout(); };
  video.addEventListener("loadedmetadata", layout);
  layout();
  box.append(el("div", {className: "track"}, fill, lo, hi), ends);
  return box;
}

function verdict(c, s, v) {
  if (s.verdict === v) delete s.verdict; else s.verdict = v;
  if (s.verdict !== "reject") { unlearn(s); delete s.reason; }
  save(); refresh(c, s);
}

const example = s => `${s.src}@${t(s.start)}`;
const lessonFor = s => state.lessons.findIndex(l => l.example === example(s));
function learn(s) {
  if (lessonFor(s) < 0) state.lessons.push({rule: s.reason?.trim() || "avoid shots like this", example: example(s), date: today()});
  save();
}
function unlearn(s) { const i = lessonFor(s); if (i >= 0) { state.lessons.splice(i, 1); save(); } }
function relearn(s) { const i = lessonFor(s); if (i >= 0) state.lessons[i].rule = s.reason?.trim() || "avoid shots like this"; }

function drawLessons() {
  $("#lessons").replaceChildren(...state.lessons.map(l => {
    const drop = el("button", {type: "button", textContent: "×", title: "Forget this lesson", "aria-label": "Forget " + l.rule});
    drop.onclick = () => {
      state.lessons.splice(state.lessons.indexOf(l), 1);
      save();
      const c = l.example && [...document.querySelectorAll("article")].find(a => a.dataset.example === l.example);
      if (c) refresh(c, c.querySelector(".player").segment);  // untick its "avoid" box
    };
    return el("li", {}, l.rule, l.example ? el("small", {textContent: ` (${name(l.example.split("@")[0])})`}) : "", drop);
  }));
}

$("#add-lesson").onsubmit = e => {
  e.preventDefault();
  const rule = e.target.rule.value.trim();
  if (rule) { state.lessons.push({rule, date: today()}); e.target.reset(); save(); }
};
load();
