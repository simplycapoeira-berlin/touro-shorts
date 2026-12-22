// Picking a cover's frame by hand: choose the video, go through its cuts (or any other footage of the project)
// frame by frame, and make the cover from exactly that frame, in the usual design (thumbnail.make).
// It is a dialog, outside the page's work area, so new results never redraw it under the person.
import { alertBox, el, fileName } from "./dom.js";

const FPS = 30;  // the render's (timeline.py): one press of an arrow is one of its frames
const AROUND = 1;  // seconds of the clip shown on each side of a cut: the best moment may be just outside it
const OLD = "Is the touro-shorts folder on this computer up to date (git pull)?";

const button = (label, onclick, className = "ask") => el("button", { type: "button", className, textContent: label, onclick });
const range = (s) => `${s.start.toFixed(1)}–${s.end.toFixed(1)} s`;

export async function pickCover(app, p, cover = "") {
  const body = el("div", { className: "body" }, el("p", { className: "empty", textContent: "Reading the project's videos…" }));
  const dialog = el("dialog", { className: "cover", "aria-label": "Pick a cover frame" },
    el("div", { className: "row head" }, el("h2", { textContent: `Cover for ${p.title}` }), button("Close", () => dialog.close())), body);
  dialog.onclose = () => dialog.remove();
  document.body.append(dialog);
  dialog.showModal();
  const { ok, text } = await app.backend.step("covers", [p.name]).catch((error) => ({ ok: false, text: error.message }));
  if (!ok) return void body.replaceChildren(alertBox("Can't read the project's videos", `${text.trim()} ${OLD}`));
  const videos = JSON.parse(text);
  if (!videos.length) return void body.replaceChildren(el("p", { className: "empty", textContent: "This project has no video yet. Ask Claude to make one first: the cover takes its name from it." }));
  body.replaceChildren(...picker(app, p, videos, videos.find((v) => cover.startsWith(`${v.title}-cover-v`)) || videos.find((v) => !v.problem) || videos[0]));
}

function picker(app, p, videos, video) {
  const stage = el("div", { className: "media" }), result = el("div", { className: "made", role: "status" });
  const slider = el("input", { type: "range", step: 1, "aria-label": "Frame" }), time = el("span", { className: "time" });
  const parts = el("div", { className: "row", role: "group", "aria-label": "Parts of the video" });
  const now = { src: "", frame: 0 };
  const player = () => stage.querySelector("video");
  const seen = () => (player() && !player().paused ? Math.floor(player().currentTime * FPS) : now.frame);  // the frame on screen

  const paint = () => {
    slider.value = now.frame;
    const at = (now.frame / FPS).toFixed(2);
    time.textContent = `${fileName(now.src)} · ${at} s`;
    slider.setAttribute("aria-valuetext", `${at} s`);
  };
  const show = (frame) => {
    now.frame = Math.min(Math.max(frame, +slider.min), +slider.max);
    player()?.pause();
    if (player()) player().currentTime = (now.frame + 0.5) / FPS;  // its middle, so rounding never shows the one before
    paint();
  };
  // Opens a stretch of a clip at a second of it; without start and end, the whole clip.
  const open = async ({ src, start = null, end = null }, at) => {
    const same = now.src === src && player();
    now.src = src;
    if (!same) {
      make.disabled = true;
      const say = (text) => now.src === src && stage.replaceChildren(el("p", { className: "empty", textContent: text }));
      say("Loading…");
      try {
        const url = await app.backend.media(src, say);
        const v = el("video", { src: url, muted: true, playsInline: true, preload: "auto" });
        await new Promise((done, failed) => {
          v.onloadedmetadata = done;
          v.onerror = () => failed(new Error("this app can't decode the video"));
        });
        if (now.src !== src) return;  // another clip was picked meanwhile
        v.ontimeupdate = () => {
          if (v.paused) return;
          now.frame = seen();
          if (now.frame >= +slider.max) show(now.frame); else paint();
        };
        v.onplay = v.onpause = () => { play.textContent = v.paused ? "▶ Play" : "❚❚ Stop here"; };
        stage.replaceChildren(v);
      } catch (error) {
        if (now.src === src) stage.replaceChildren(alertBox(`Can't play ${fileName(src)} here`, error.message));
        return;
      }
    }
    const last = Math.max(0, Math.floor(player().duration * FPS) - 1);
    slider.min = start === null ? 0 : Math.max(0, Math.floor((start - AROUND) * FPS));
    slider.max = end === null ? last : Math.min(last, Math.ceil((end + AROUND) * FPS));
    make.disabled = Boolean(video.problem);
    show(Math.round(at * FPS));
  };

  slider.oninput = () => show(+slider.value);
  const play = button("▶ Play", () => (player()?.paused ? player().play().catch(() => {}) : show(seen())));
  const make = button("Make the cover", async () => {
    show(seen());
    const at = (now.frame / FPS).toFixed(3), chosen = video;
    make.disabled = true;
    result.replaceChildren(el("p", { className: "empty", textContent: "Making the cover from this frame…" }));
    const { ok, text, busy } = await app.step("thumbnail", [chosen.edit, at, now.src], `Making a cover for ${chosen.title}…`);
    make.disabled = Boolean(video.problem);
    if (!ok) return void result.replaceChildren(alertBox("The cover wasn't made", busy ? "Another step is still running: wait for it to finish, then try again." : text.trim()));
    const file = fileName(text.trim().split("\n").pop());
    const url = await app.backend.media(`gold/${p.name}/${file}`).catch(() => "");
    result.replaceChildren(...(url ? [el("img", { src: url, alt: file })] : []), el("p", {}, el("strong", { textContent: file }),
      " is in Edits, ready to share. Not right yet? Pick another frame and make it again: each cover is a new version."));
  }, "big");

  const footage = el("select", { "aria-label": "Other footage", onchange: () => {
    const picked = others[footage.value];
    if (picked) open(picked, picked.start === undefined ? 0 : (picked.start + picked.end) / 2);
    mark(null);
  } });
  const others = [...p.segments.filter((s) => s.verdict !== "reject"), ...p.clips.map((src) => ({ src }))];
  footage.append(el("option", { value: "", textContent: "Other footage…" }), ...others.map((s, i) =>
    el("option", { value: i, textContent: s.start === undefined ? `${fileName(s.src)}, the whole clip` : `${fileName(s.src)} · ${range(s)}${s.label ? ` · ${s.label}` : ""}` })));
  const mark = (pressed) => { for (const b of parts.children) b.setAttribute("aria-pressed", String(b === pressed)); };

  const choose = (v) => {
    video = v;
    result.replaceChildren(...(v.problem ? [alertBox("This video can't have a cover yet", `${v.problem}. Ask Claude to fix it.`)] : []));
    make.disabled = true;
    parts.replaceChildren(...(v.parts || []).map((c) => {
      const b = button(c.part, () => { footage.value = ""; mark(b); open(c, c.start || 0); });
      return b;
    }));
    footage.value = "";
    if (v.problem) return;
    const own = v.parts.findIndex((c) => c.src === v.src && (c.start || 0) <= v.at && v.at <= (c.end ?? Infinity));
    mark(parts.children[own]);
    open(v.parts[own] || { src: v.src }, v.at);  // where the cover's own choice is: often a few frames away
  };
  const which = el("select", { "aria-label": "Video", onchange: () => choose(videos[which.value]) },
    ...videos.map((v, i) => el("option", { value: i, textContent: v.title, selected: v === video })));
  choose(video);
  return [stage, el("div", { className: "controls" },
    el("label", {}, "The cover is for", which),
    el("div", {}, el("p", { textContent: "Go to a part of the video, or to other footage of the project" }), parts, footage),
    el("div", {}, el("p", { textContent: "Move to the exact frame (← → on the slider moves one frame)" }), slider,
      el("div", { className: "row" }, button("‹ Frame", () => show(now.frame - 1)), button("Frame ›", () => show(now.frame + 1)), play, time)),
    make, result)];
}
