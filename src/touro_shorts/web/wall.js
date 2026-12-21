// The friends' wall on its own (wall.html): Share alone, from its database, with no access to any computer,
// so it can be shared by invitation (decisions/sharing.md). Friends open it read-only. The editing app shows
// it inside its Share tab and talks to it through the embed's input: { editor: true } turns on Mark published
// and editing, and { share: { nonce, project, render, link, poster: { name, data } } } adds a version
// (share.catalog). The wall answers with { done: nonce } or { failed: nonce, why }, and tells the app what is
// on it whenever that changes, { list: [{ project, file, status }] }, so Edits can mark those versions.
import { problem } from "./dom.js";
import { catalog, share } from "./share.js";

const app = { page: "share", friend: true, checked: false, data: { projects: [] } };
let view = share(app), done = "", told = null, on = [];

// What is on the wall, for the editing app only (friends' views tell nobody).
function tell(embed) {
  if (embed && !app.friend) embed.emit({ list: on.map((v) => ({ project: String(v.project || ""), file: String(v.file || ""), status: v.status })) });
}

function draw() {
  document.body.classList.toggle("friend", app.friend);
  view();
}

// The poster comes as a data: URL, which fetch can't read here: decode it by hand.
function file({ name, data }) {
  const [head, body] = data.split(",");
  const bytes = Uint8Array.from(atob(body), (c) => c.charCodeAt(0));
  return new File([bytes], name, { type: (head.match(/^data:([^;]+)/) || [])[1] || "image/jpeg" });
}

async function heard(embed, input) {
  if (!input || typeof input !== "object") return;
  if (app.friend !== !input.editor) {
    app.friend = !input.editor;
    draw();
    tell(embed);
  }
  const ask = input.share;
  if (!ask || !ask.nonce || ask.nonce === done) return;
  done = ask.nonce;  // the same ask comes again with every update until the app clears it
  try {
    if (!app.db) throw new Error("the wall's database didn't answer");
    await catalog(app, { project: String(ask.project), render: String(ask.render), link: String(ask.link || ""), poster: ask.poster?.data ? file(ask.poster) : null });
    embed.emit({ done: ask.nonce });
  } catch (error) {
    embed.emit({ failed: ask.nonce, why: error.message });
    problem(`${ask.render} didn't join the wall`, error.message);
  }
}

draw();
if (window.claude) {
  const [db, assets, embed, downloads] = await Promise.all(["db", "assets", "embed", "downloads"].map((name) => window.claude.use(name).catch(() => null)));
  Object.assign(app, { db, assets, downloads, checked: true });
  view = share(app);
  draw();
  if (embed) {
    told = embed;
    app.listed = (videos) => { on = videos; tell(told); };
    embed.fit?.(true);
    embed.onInput?.((input) => heard(embed, input));
    heard(embed, embed.input?.());
  }
} else {
  app.checked = true;
  draw();
}
