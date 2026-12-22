// The project panel left of Clips and Edits: every project by its title, with its name (its folder in every
// layer) as the ID, its state, whether friends have it, its dates and counts; to search, filter, sort and size.
import { $, el } from "./dom.js";
import { kind, player } from "./views.js";

// Folder names are plain slugs; these words get their Portuguese spelling back in a title.
const SPELLED = { au: "aú", role: "rolê", pisao: "pisão", chao: "chão", bencao: "bênção", cabecada: "cabeçada", relogio: "relógio", helicoptero: "helicóptero" };
const STAGES = ["filmed", "clipped", "edited"];
const SHARING = { no: "Not shared", shared: "Shared", published: "Published" };

const base = (name) => name.replace(/^\d{6}-/, "");
const count = (n, one) => `${n} ${one}${n === 1 ? "" : "s"}`;
const words = (state) => state[0].toUpperCase() + state.slice(1);

function title(name) {
  const text = base(name).split("-").map((w) => SPELLED[w] || w).join(" ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

// The shoot date at the start of the name (YYMMDD), or null: a name without one, or with no such day.
function shot(name) {
  const [, y, m, d] = name.match(/^(\d\d)(\d\d)(\d\d)-/) || [];
  const date = new Date(`20${y}-${m}-${d}T12:00`);
  return Number.isNaN(+date) ? null : date;
}

const day = (date) => date.toLocaleDateString(undefined, { day: "numeric", month: "short", ...(date.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
function ago(date) {
  const days = Math.round((new Date().setHours(12, 0, 0, 0) - new Date(date).setHours(12, 0, 0, 0)) / 864e5);
  return days <= 0 ? "today" : days === 1 ? "yesterday" : days < 7 ? `${days} days ago` : day(date);
}

// Adds to each project what the panel and the cards say about it. `videos` is the Share list, or null where
// it can't be read (the local page, or before it answered): then nothing is said about sharing.
export function describe(projects, videos) {
  for (const p of projects) {
    const covers = p.out.filter((f) => kind(f) === "thumbnail"), todo = p.segments.filter((s) => !s.verdict).length;
    Object.assign(p, {
      title: title(p.name), shot: shot(p.name), covers, versions: p.out.length - covers.length, shared: videos && [],
      facts: [count(p.clips.length, "clip"), count(p.silver.length, "piece"), count(p.out.length - covers.length, "version"),
        ...(covers.length ? [count(covers.length, "cover")] : []), ...(todo ? [`${todo} to review`] : [])].join(" · "),
    });
  }
  for (const v of videos || []) {
    // Entries from before projects had a date in their name belong to the oldest project of that move.
    const owner = projects.find((p) => p.name === v.project) || projects.findLast((p) => base(p.name) === v.project);
    owner?.shared.push(v);
  }
  for (const p of projects) {
    const out = p.shared?.filter((v) => (v.kind || "video") === "video");  // a cover alone isn't the video
    p.sharing = out && (out.some((v) => v.status === "published") ? "published" : out.length ? "shared" : "no");
  }
}

const byName = (a, b) => a.title.localeCompare(b.title) || a.name.localeCompare(b.name);
const newest = (a, b) => (b.shot || 0) - (a.shot || 0) || a.name.localeCompare(b.name);
const SORTS = {
  newest: ["Newest shoot", newest],
  oldest: ["Oldest shoot", (a, b) => (a.shot || 0) - (b.shot || 0) || a.name.localeCompare(b.name)],
  changed: ["Last updated", (a, b) => (b.changed || 0) - (a.changed || 0) || newest(a, b)],
  name: ["Name, A to Z", byName],
  versions: ["Most versions", (a, b) => b.versions - a.versions || newest(a, b)],
};

// The width and the order are this person's, kept on this computer; a filter isn't, so no visit starts with projects missing.
const kept = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const keep = (key, value) => { try { localStorage.setItem(key, value); } catch { /* a preference, not data */ } };
const [MIN, WIDTH, MAX, STEP] = [200, 300, 640, 20];  // px

function grip(nav) {
  const bar = el("div", { className: "grip", tabIndex: 0, role: "separator", title: "Drag to resize, double-click to reset", "aria-label": "Panel width", "aria-orientation": "vertical", "aria-valuemin": MIN, "aria-valuemax": MAX });
  const size = (px) => {
    const width = Math.round(Math.min(MAX, Math.max(MIN, px || WIDTH)));
    document.body.style.setProperty("--panel", `${width}px`);
    bar.setAttribute("aria-valuenow", width);
    return width;
  };
  const set = (px) => keep("sc-panel-width", size(px));
  size(Number(kept("sc-panel-width")));
  bar.onpointerdown = (e) => { e.preventDefault(); bar.focus(); bar.setPointerCapture(e.pointerId); };
  bar.onpointermove = (e) => { if (bar.hasPointerCapture(e.pointerId)) set(e.clientX - nav.getBoundingClientRect().left); };
  bar.ondblclick = () => set(WIDTH);
  bar.onkeydown = (e) => {
    const to = { ArrowLeft: nav.offsetWidth - STEP, ArrowRight: nav.offsetWidth + STEP, Home: MIN, End: MAX }[e.key];
    if (to) { e.preventDefault(); set(to); }
  };
  return bar;
}

// Builds the panel once and returns what redraws its list: a redraw (new results come in by themselves)
// never takes the search box, an open menu or the scroll away.
export function panel(app) {
  const nav = $("#nav"), view = { q: "", stage: "", sharing: "", sort: kept("sc-panel-sort") in SORTS ? kept("sc-panel-sort") : "newest" };
  let opened = "";  // the project last scrolled to
  const pictures = new Map();  // a cover's picture, kept between redraws so it doesn't blink

  const menu = (key, label, options) => {
    const select = el("select", { "aria-label": label, onchange: () => { view[key] = select.value; if (key === "sort") keep("sc-panel-sort", select.value); draw(); } },
      ...options.map(([value, text]) => el("option", { value, textContent: text, selected: view[key] === value })));
    return select;
  };
  const search = el("input", { type: "search", placeholder: "Find a project", "aria-label": "Find a project" });
  search.oninput = () => { view.q = search.value; draw(); };
  search.onkeydown = (e) => { if (e.key === "Enter") list.querySelector("a")?.click(); };  // the first match
  const stage = menu("stage", "State", [["", "Any state"], ...STAGES.map((s) => [s, words(s)])]);
  const sharing = menu("sharing", "Sharing", [["", "Shared or not"], ...Object.entries(SHARING)]);
  const sort = menu("sort", "Sort by", Object.entries(SORTS).map(([key, [label]]) => [key, label]));
  const all = el("a", { className: "all" }), found = el("span", { role: "status" }), list = el("div", { className: "list" });
  const clear = el("button", { type: "button", className: "ask", textContent: "Clear", onclick: () => {
    Object.assign(view, { q: "", stage: "", sharing: "" });
    search.value = stage.value = sharing.value = "";
    draw();
    search.focus();
  } });
  nav.replaceChildren(
    el("div", { className: "tools" }, all, search, el("div", { className: "menus" }, stage, sharing, sort), el("div", { className: "found" }, found, clear)),
    list, grip(nav));

  function picture(p) {
    const cover = p.covers[0] || p.picture;  // else a frame of its own footage (studio.js, illustrate)
    if (!cover) return el("span", { className: "pic none", "aria-hidden": "true", title: p.unpictured ? `No picture: ${p.unpictured}` : "", textContent: p.title.charAt(0) });
    if (!pictures.has(cover)) pictures.set(cover, el("span", { className: "pic", "aria-hidden": "true" }, player(app.backend, cover)));
    return pictures.get(cover);
  }

  function row(p) {
    const says = p.sharing === "no" && p.shared.length ? "Only a cover shared" : SHARING[p.sharing];
    const dates = [p.shot && `Shot ${day(p.shot)}`, p.changed && `updated ${ago(new Date(p.changed * 1000))}`].filter(Boolean).join(" · ");
    return el("a", { className: "project", href: `#${app.page}-${p.name}`, "aria-current": String(app.project === p.name) },
      picture(p),
      el("span", { className: "about" },
        el("strong", { textContent: p.title }), el("small", { className: "id", textContent: p.name }),
        el("span", { className: "states" }, el("small", { className: "stage " + p.stage, textContent: words(p.stage) }), ...(p.sharing ? [el("small", { className: "stage sharing " + p.sharing, textContent: says })] : [])),
        el("small", { textContent: dates }), el("small", { className: "facts", textContent: p.facts })));
  }

  function matches(p) {
    const text = [p.title, p.name, p.shot && day(p.shot)].join(" ").toLowerCase();
    return (!view.stage || p.stage === view.stage) && (!view.sharing || p.sharing === view.sharing) && view.q.toLowerCase().split(/\s+/).every((w) => text.includes(w));
  }

  function draw() {
    const projects = app.data.projects, focused = list.contains(document.activeElement) && document.activeElement.hash;
    sharing.hidden = !projects.some((p) => p.sharing);  // nothing to filter by where the Share list can't be read
    const shown = projects.filter(matches).sort(SORTS[view.sort][1]), filtered = Boolean(view.q.trim() || view.stage || view.sharing);
    Object.assign(all, { href: "#" + app.page, textContent: "All projects" }).setAttribute("aria-current", String(!app.project));
    found.textContent = filtered ? `${shown.length} of ${count(projects.length, "project")}` : count(projects.length, "project");
    clear.hidden = !filtered;
    list.replaceChildren(...(shown.length ? shown.map(row) : [el("p", { className: "empty", textContent: filtered ? "No project matches." : "No projects yet." })]));
    if (opened !== app.project) list.querySelector("[aria-current=true]")?.scrollIntoView({ block: "nearest" });  // opened by a card, a link or Back
    opened = app.project;
    if (focused) [...list.querySelectorAll("a")].find((a) => a.hash === focused)?.focus();
  }
  return draw;
}
