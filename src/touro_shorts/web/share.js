// Share (gold): the list friends see. An editor sees every shared video and thumbnail as a poster of its own
// with its status, caption, link and numbers, managed in the app's database (collection `videos`): Mark
// published, edit, Unshare. A friend sees one card per project, which opens a pop-up with all its videos
// and thumbnails, each with its own Download (a link to that one file in the shared Drive, never the whole
// folder). The friends' wall (wall.html, at WALL) is an artifact of its own, since the
// app needs the computer and such a page can't be shared by invitation; a scheduled sync copies the list
// there (decisions/sharing.md). Without a database (the local `touro-shorts studio` page) Share lists the
// gold files on this computer instead.
import { $, alertBox, el, fileName, problem } from "./dom.js";
import { kind as kindOf, player } from "./views.js";

export const WALL = "https://claude.ai/artifact/KLChQ3B65Pm5hMmiKJbt3X";

export const GOLD = [["ready", "Ready to post"], ["scheduled", "Scheduled"], ["published", "Published"]];
const LABEL = Object.fromEntries(GOLD);
const FLOW = { ready: 0, scheduled: 1, published: 2 };
const TYPES = ["steps", "hook", "fail", "sequence", "fun", "other"];
const KINDS = [["video", "Videos"], ["thumbnail", "Thumbnails"]];
const kindIs = (v) => v.kind || "video";  // entries from before thumbnails are videos
const FIELDS = ["title", "move", "type", "status", "players", "shot", "pub", "drive", "url", "caption", "notes", "views", "likes", "comments", "saves"];
const NUMBERS = ["views", "likes", "comments", "saves"];

const https = (url) => (/^https:\/\/[^\s"'<>]+$/.test(url || "") ? url : "");
const blob = (id) => (/^[A-Za-z0-9_-]+$/.test(id || "") ? "/_blob/" + id : "");
const today = () => new Date().toLocaleDateString("sv");  // yyyy-mm-dd in local time
const short = (iso) => (iso ? new Date(iso + "T12:00").toLocaleDateString(undefined, { day: "numeric", month: "short" }) : "");
const big = (n) => (n >= 1e4 ? (n / 1e3).toFixed(n >= 1e5 ? 0 : 1).replace(/\.0$/, "") + "k" : Number(n).toLocaleString());

// The edit a render is a version of: its name without the version.
const editOf = (render) => render.replace(/-v\d+\.\w+$/, "");
const kind = (render) => TYPES.find((t) => render.includes(t)) || "other";
// What a card is called until someone edits it: the edit's own name, since a project can share several
// edits; the project's when the edit names only its date and type ("261120-steps").
const named = (project, render) => (editOf(render).replace(/-cover$/, "").replace(/^\d{6}-?/, "").replace(new RegExp(`(^|-)(${TYPES.join("|")})$`), "")
  || project.replace(/^\d{6}-/, "")).replace(/-/g, " ");

// A friend's wall: the entries of one project as one, in the list's order. Its status is its first video's,
// so a cover still marked ready never makes a published video look new. Its name is the project's, written
// as an entry writes it when one does ("Aú batido" for 261208-au-batido); its picture is the
// thumbnail chosen for it (`front` on that entry), else the one of that name, else any, else a video's frame.
const plain = (text) => (text || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-");
function projects(entries) {
  const groups = new Map();
  for (const v of entries) {
    const key = v.project || v.id;
    groups.set(key, [...(groups.get(key) || []), v]);
  }
  return [...groups].map(([id, items]) => {
    const videos = items.filter((v) => kindIs(v) === "video"), thumbnails = items.filter((v) => kindIs(v) === "thumbnail");
    const own = plain((items[0].project || "").replace(/^\d{6}-/, ""));
    const names = [...videos, ...thumbnails].flatMap((v) => [v.title, v.move]);
    const name = names.find((n) => own && plain(n) === own) || own.replace(/-/g, " ") || items[0].title || "";
    const { thumb } = [...thumbnails.filter((v) => v.front), ...thumbnails.filter((v) => plain(v.title).startsWith(own)), ...thumbnails, ...videos].find((v) => blob(v.thumb)) || {};
    return { id, videos, thumbnails, thumb, title: name.charAt(0).toUpperCase() + name.slice(1), status: (videos[0] || items[0]).status, shot: items.map((v) => v.shot || "").sort().pop(), views: videos.reduce((n, v) => n + (v.views || 0), 0) };
  });
}
const some = (n, what) => (n ? [`${n} ${what}${n > 1 ? "s" : ""}`] : []);

// After Share with friends: the video joins the list as ready, or the entry of that same edit moves to the
// new version (found by its file: older entries have ids of their own). Another edit of the project is
// another entry, whatever its type, so it never takes over a title or a published status. `poster` (a File)
// becomes its picture: a frame of that version, so the wall never shows a blank card or an older cut. A
// thumbnail is an entry of its own per cover version, since each is an alternative to pick from. `link` is
// the file's own Drive link; a new version without one drops the old version's, so Download never opens
// the wrong one.
export async function catalog({ db, assets }, { project, render, poster = null, link = "" }) {
  const thumbnail = kindOf(render) === "thumbnail";
  const id = `${project}--${thumbnail ? render.replace(/\.\w+$/, "") : editOf(render)}`;
  const same = (d) => d.id === id || (!thumbnail && d.data().project === project && editOf(d.data().file || "") === editOf(render));
  const found = (await db.collection("videos").get()).docs.find(same);
  const old = found?.data() || {};
  const version = "v" + (render.match(/-v(\d+)\.\w+$/) || [0, 1])[1];
  const doc = { project, version, file: render, layer: "gold", kind: kindOf(render), drive: https(link), updated: new Date().toISOString() };
  const title = named(project, render) + (thumbnail ? ` ${kind(render)} thumbnail ${version}` : "");
  if (!found) Object.assign(doc, { title, move: "", type: kind(render), players: "Touro", shot: "20" + project.slice(0, 2) + "-" + project.slice(2, 4) + "-" + project.slice(4, 6) });
  if (!["scheduled", "published"].includes(old.status)) doc.status = "ready";
  if (poster && assets) doc.thumb = (await assets.upload(poster)).id;
  await db.collection("videos").doc(found?.id || id).set({ ...old, ...doc });
}

function poster(v, app, ...extra) {
  if (v.local) return el("div", { className: "poster" }, player(app.backend, v.local), ...extra);
  if (blob(v.thumb)) return el("div", { className: "poster" }, el("img", { src: blob(v.thumb), alt: "", loading: "lazy" }), ...extra);
  const words = (v.move || v.title || "new").split(/[ ,:]+/).filter(Boolean), last = words.pop() || "";
  return el("div", { className: "poster blank" }, el("span", {}, words.join(" ") + " ", el("mark", { textContent: last })), ...extra);
}

export function share(app) {
  const state = { videos: [], loaded: false, filter: "", kind: "", q: "", editing: null };

  function list() {
    const q = state.q.trim().toLowerCase();
    const found = (v) => [v.title, v.move, v.caption, v.notes, v.players, v.project].join(" ").toLowerCase().includes(q);
    return cards()
      .filter((c) => (!state.filter || c.status === state.filter) && (!state.kind || kindIs(c) === state.kind))
      .filter((c) => !q || (app.friend ? [c, ...c.videos, ...c.thumbnails] : [c]).some(found))
      .sort(order);
  }

  const order = (a, b) => FLOW[a.status] - FLOW[b.status] || (b.shot || "").localeCompare(a.shot || "");
  const gold = () => state.videos.filter((v) => FLOW[v.status] !== undefined);
  const cards = () => (app.friend ? projects(gold().sort(order)) : gold());  // what one card stands for

  const sticker = (v) => el("span", { className: "sticker " + v.status, textContent: LABEL[v.status] });
  const seen = (v) => (v.views ? [el("span", { className: "views", textContent: "▶ " + big(v.views) })] : []);

  // What anyone can do with one entry: open its post, keep its file.
  function takes(v) {
    // A thumbnail saves as the picture itself through claude.ai's downloads (on an iPhone, the share sheet's
    // Save Image): a page in claude.ai's frame can't download by a link. Without that, its Drive link, as videos.
    const picture = kindIs(v) === "thumbnail" && app.downloads && blob(v.thumb);
    const link = https(v.drive);  // that one file: the whole gold folder lost friends on phones
    return [
      ...(v.status === "published" && https(v.url) ? [el("a", { className: "btn sm ghost", href: https(v.url), rel: "noopener", target: "_blank", textContent: "Open post", onclick: (e) => e.stopPropagation() })] : []),
      ...(picture ? [el("button", { className: "btn sm ghost", type: "button", textContent: "Download", onclick: (e) => { e.stopPropagation(); keep(v, picture, e.target); } })]
        : link ? [el("a", { className: "btn sm ghost", href: link, rel: "noopener", target: "_blank", textContent: "Download", onclick: (e) => e.stopPropagation() })] : []),
    ];
  }

  const about = (v) => [v.type, v.players, v.status === "published" && v.pub ? "Out " + short(v.pub) : v.shot && "Shot " + short(v.shot)];

  const tile = (open, ...kids) => el("article", { className: "card", tabIndex: 0, onclick: open, onkeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); open(); } } }, ...kids);  // the same Enter would also submit the opened form

  function projectCard(p) {
    const meta = [...some(p.videos.length, "video"), ...some(p.thumbnails.length, "thumbnail"), ...(p.shot ? [short(p.shot)] : [])].join(" · ");
    const card = tile(() => openProject(p), poster(p, app, sticker(p), ...seen(p)), el("h3", { textContent: p.title }), el("div", { className: "meta", textContent: meta }));
    card.setAttribute("aria-haspopup", "dialog");
    return card;
  }

  // A project's pop-up: everything there is to keep, videos first.
  function openProject(p) {
    const item = (v) => {
      const acts = takes(v);
      return el("article", { className: "item" }, poster(v, app, sticker(v), ...seen(v)), el("h4", { textContent: v.title }),
        el("div", { className: "meta", textContent: about(v).filter(Boolean).join(" · ") }),
        el("div", { className: "acts" }, ...(acts.length ? acts : [el("span", { className: "meta", textContent: "No file to download yet" })])));
    };
    const part = (label, items) => (items.length ? [el("section", {}, el("h3", { textContent: label }), el("div", { className: "items" }, ...items.map(item)))] : []);
    const close = el("button", { type: "button", className: "btn sm", textContent: "Close", onclick: () => dialog.close() });
    const dialog = el("dialog", { className: "project", "aria-label": p.title, onclick: (e) => { if (e.target === dialog) dialog.close(); } },  // a tap outside
      el("div", { className: "dh" }, el("h2", { textContent: p.title }), close),
      el("div", { className: "parts" }, el("div", { className: "fails" }), ...part("Videos", p.videos), ...part("Thumbnails", p.thumbnails)));
    dialog.onclose = () => dialog.remove();
    document.body.append(dialog);
    dialog.showModal();
  }

  function card(v) {
    const what = kindIs(v) === "thumbnail" ? "Thumbnail" : "Video";  // said on the poster itself: the two look alike
    const badge = el("span", { className: "kindtag " + kindIs(v), textContent: (what === "Video" ? "▶ " : "▣ ") + what });
    const acts = [
      ...(v.status !== "published" && app.db ? [el("button", { className: "btn sm", type: "button", textContent: "Mark published", onclick: (e) => { e.stopPropagation(); published(v, e.target); } })] : []),
      ...(app.db ? [el("button", { className: "btn sm ghost", type: "button", textContent: "Unshare", onclick: (e) => { e.stopPropagation(); unshare(v, e.target); } })] : []),
      ...takes(v),
    ];
    const meta = [what, ...about(v)].filter(Boolean).join(" · ");
    return tile(() => app.db && edit(v), poster(v, app, sticker(v), badge, ...seen(v)), el("h3", { textContent: v.title }), el("div", { className: "meta", textContent: meta }), el("div", { className: "acts" }, ...acts));
  }

  function wall() {
    const shown = list(), why = state.loaded ? "Nothing in gold yet. Share a version from Edits." : app.checked ? "Open this page on claude.ai, signed in, to see the videos." : "Loading videos…";
    return el("div", { className: "wall" }, ...(shown.length ? shown.map(app.friend ? projectCard : card) : [el("div", { className: "empty", textContent: why })]));
  }

  function draw() {
    if (app.page !== "share") return;
    const all = cards(), count = (s) => all.filter((v) => v.status === s).length;
    const chip = (s, label, n, key = "filter") => el("button", { type: "button", className: "chip", "aria-pressed": String(state[key] === s), onclick: () => { state[key] = state[key] === s && key === "kind" ? "" : s; draw(); } }, label, el("b", { textContent: String(n) }));
    const kinds = app.friend ? [] : KINDS.map(([k, l]) => chip(k, l, all.filter((v) => kindIs(v) === k).length, "kind"));  // a project holds both
    const nums = [[all.length, app.friend ? "projects" : "in gold"], [count("ready") + count("scheduled"), "ready to go"], [count("published"), "published"]];
    // Typing redraws the wall alone: redrawing the bar would take the search box away from under the cursor.
    const search = el("input", { id: "q", type: "search", value: state.q, placeholder: "Search", "aria-label": "Search title, move, caption, notes", oninput: (e) => { state.q = e.target.value; $(".wall").replaceWith(wall()); } });
    $("#work").replaceChildren(
      el("section", { className: "hero" },
        el("p", { className: "kick", textContent: "4 · Share · gold" }),
        el("h2", {}, "Every short, ready to ", el("mark", { textContent: "share" })),
        el("p", { textContent: app.friend ? "These are the group's finished projects. Open one to download its videos and thumbnails, and post them anywhere." : "What you share lands here, and on the friends' wall within the hour. Mark one published once it's live, or unshare it." }),
        el("div", { className: "nums" }, ...nums.map(([n, l]) => el("div", {}, el("strong", { textContent: String(n) }), el("small", { textContent: l })))),
        ...(app.db && !app.friend ? [el("a", { className: "btn sm", href: WALL, rel: "noopener", target: "_blank", textContent: "Open the friends' wall" })] : [])),
      el("div", { className: "bar" }, chip("", "All", all.length), ...GOLD.map(([s, l]) => chip(s, l, count(s))), ...kinds, search),
      wall(),
    );
    $("#asks")?.replaceChildren();  // the wall on its own has no requests
  }

  async function save(v) {
    const { id, local, ...data } = { ...v, updated: new Date().toISOString() };
    try {
      await app.db.collection("videos").doc(id).set(data);
    } catch (error) {
      problem(`Couldn't save ${v.title || "the video"}`, error.message);
    }
  }

  // The picture, saved where the viewer says yes; a no is theirs to give, anything else says why.
  async function keep(v, picture, button) {
    button.disabled = true;
    try {
      const data = await (await fetch(picture)).blob();
      await app.downloads.save({ filename: fileName(v.file || "thumbnail.jpg"), data });
    } catch (error) {
      if (error?.code === "declined") return;
      const why = [`Couldn't save ${v.title || "the thumbnail"}`, error?.message || String(error)];
      const fails = button.closest("dialog")?.querySelector(".fails");  // the page's own box is behind the pop-up
      fails ? fails.replaceChildren(alertBox(...why)) : problem(...why);
    } finally {
      button.disabled = false;
    }
  }

  // Off the list, and so off the friends' wall at the next sync; the file stays in gold. Pressed twice.
  async function unshare(v, button) {
    if (!button.dataset.armed) {
      Object.assign(button, { textContent: "Press again to unshare" }).dataset.armed = "1";
      return setTimeout(() => { delete button.dataset.armed; button.textContent = "Unshare"; }, 3000);
    }
    try {
      await app.db.collection("videos").doc(v.id).delete();
    } catch (error) {
      problem(`Couldn't unshare ${v.title || "the video"}`, error.message);
    }
  }

  function published(v, button) {
    button.textContent = "axé!";
    save({ ...v, status: "published", pub: v.pub || today() });
  }

  function edit(v) {
    const input = (k) => {
      if (k === "type") return el("select", { name: k }, ...TYPES.map((t) => el("option", { value: t, textContent: t, selected: v.type === t })));
      if (k === "status") return el("select", { name: k }, ...GOLD.map(([s, l]) => el("option", { value: s, textContent: l, selected: v.status === s })));
      if (k === "caption" || k === "notes") return el("textarea", { name: k, value: v[k] ?? "" });
      const type = NUMBERS.includes(k) ? "number" : k === "shot" || k === "pub" ? "date" : k === "drive" || k === "url" ? "url" : "text";
      return el("input", { name: k, type, value: v[k] ?? "" });
    };
    const names = { drive: "This video in Google Drive", url: "Instagram link", shot: "Shoot date", pub: "Publish date", caption: "Caption and hashtags" };
    const form = el("form", { className: "fields", method: "dialog" },
      ...FIELDS.map((k) => el("label", { className: ["title", "drive", "url", "caption", "notes"].includes(k) ? "full" : "" }, names[k] || k[0].toUpperCase() + k.slice(1), input(k))),
      el("div", { className: "fb" }, el("button", { type: "button", className: "btn ghost", textContent: "Cancel", onclick: () => dialog.close() }), el("button", { className: "btn", textContent: "Save" })));
    const dialog = el("dialog", {}, el("div", { className: "dh" }, el("h2", { textContent: v.title || "video" })), form);
    form.onsubmit = () => {
      const data = Object.fromEntries(new FormData(form));
      for (const k of NUMBERS) data[k] = data[k] === "" ? null : Number(data[k]);
      if (data.status === "published" && !data.pub) data.pub = today();
      save({ ...v, ...data });
    };
    dialog.onclose = () => dialog.remove();
    document.body.append(dialog);
    dialog.showModal();
  }

  // The list: the database when there is one (claude.ai, the installed app), else this computer's gold.
  function local() {
    state.videos = app.data.projects.flatMap((p) => p.gold.filter((f) => /\.(mp4|mov|m4v|jpe?g|png)$/i.test(f))
      .map((f) => ({ id: `${p.name}--${f}`, title: f, project: p.name, status: "ready", kind: kindOf(f), local: `gold/${p.name}/${f}` })));
    state.loaded = true;
  }

  if (app.db) {
    const timer = setTimeout(() => { state.loaded = true; draw(); }, 10000);
    app.db.collection("videos").onSnapshot((snap) => {
      if (snap.metadata?.fromCache && !snap.docs.length && !state.loaded) return;
      clearTimeout(timer);
      state.videos = snap.docs.map((d) => ({ ...d.data(), id: d.id }));
      state.loaded = true;
      app.listed?.(gold());
      draw();
    }, (error) => { clearTimeout(timer); state.loaded = true; problem("Couldn't load the shared videos", error.message); draw(); });
  }
  return () => { if (!app.db && !app.friend) local(); draw(); };
}
