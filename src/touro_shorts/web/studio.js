// The studio page. One page, two backends with the same five calls:
//   state() · media(path) · chat(message, onEvent) · upload(file) · review(shoot)
// local.js when `touro-shorts studio` serves it; desktop.js when it runs as the installed artifact app.
import { $, el } from "./dom.js";
import * as local from "./local.js";
import { connect, savedRepo, setIcon } from "./desktop.js";
import { draw } from "./views.js";
import { chat, mic, say } from "./chat.js";

const app = { page: "start", project: "", data: { inbox: [], shoots: [], projects: [] } };

// The page lives in the URL (#start, #projects, #project-<name>), so back and forward work.
// Plain names only: a claude.ai artifact passes no "/" in its hash, and project folders are slugs.
function route() {
  const hash = location.hash.slice(1), project = hash.startsWith("project-") ? hash.slice(8) : "";
  Object.assign(app, { page: project || hash === "projects" ? "projects" : "start", project });
}

async function refresh() {
  try {
    app.data = await app.backend.state();
  } catch (error) {
    $("#status").textContent = "Can't read the projects: " + error.message;
  }
  draw(app);
}

async function upload(files) {
  const added = [];
  for (const [i, file] of [...files].entries()) {
    $("#status").textContent = `Uploading ${i + 1}/${files.length}: ${file.name}`;
    const { ok, text } = await app.backend.upload(file).catch((error) => ({ ok: false, text: error.message }));
    if (ok) added.push(text); else say(app.backend, "tool", `${file.name}: ${text}`);
  }
  $("#status").textContent = "";
  location.hash = "start";
  await refresh();
  if (added.length) app.send(`I just added ${added.join(", ")}. What do they show, and what should we make?`);
}

function start(backend) {
  Object.assign(app, {
    backend,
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
  addEventListener("hashchange", () => { route(); draw(app); });
  route();
  mic();
  refresh();
}

// In the desktop app: ask once where the repo is, then work on it directly.
function setup(desktop) {
  const folder = el("input", { id: "repo", value: savedRepo(), placeholder: "~/…/touro-shorts", "aria-label": "touro-shorts folder" });
  const error = el("p", { className: "empty", role: "alert" });
  const form = el("form", { id: "setup" }, el("h2", { textContent: "Where is your touro-shorts folder?" }), folder, el("button", { textContent: "Open" }), error);
  form.onsubmit = async (e) => {
    e.preventDefault();
    try {
      start(await connect(desktop, folder.value));
    } catch (err) {
      error.textContent = err.message;
    }
  };
  $("#work").replaceChildren(form);
}

// On claude.ai, outside the installed app: offer to install it, since only the app can reach the disk.
async function install(desktop) {
  const state = await desktop?.install.state();
  const open = state === "installed" && desktop.install.open;
  if (!open && state !== "available") {
    return $("#work").replaceChildren(el("p", { className: "empty", textContent: "This studio works on your own computer: install it as an app from the Claude desktop app, or run `touro-shorts studio`." }));
  }
  const button = el("button", { className: "ask", type: "button", textContent: open ? "Open the studio app" : "Install the studio as an app" });
  button.onclick = () => desktop.install[open ? "open" : "request"]();
  $("#work").replaceChildren(el("p", { textContent: "The studio reads your clips and runs Claude on your computer." }), button);
}

const desktop = await window.claude?.use("desktop");
if (desktop?.fs) setIcon(desktop).catch(() => {});
if (!window.claude) start(local);
else if (desktop?.fs) savedRepo() ? connect(desktop, savedRepo()).then(start, () => setup(desktop)) : setup(desktop);
else install(desktop);
