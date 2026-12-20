// claude.ai's services as the app sees them (window.claude.use), simulated for the feature scenarios:
// the wall's database (db), uploads (assets), embedding the wall in the app (embed) and, in the desktop
// app, the disk and shell (desktop), which call back into the test (app_world.Desktop).
// window.__seed says what the world holds. The wall embedded in the app is a same-origin frame that runs
// this script too: it uses the top page's database, so the test reads one list (window.__videos).
(() => {
  const seed = window.__seed;
  const framed = window.top !== window;
  const store = framed ? window.top.__store : (window.__store = { videos: new Map(seed.videos.map((v) => [v.id, v.data])), watchers: [] });
  const { videos, watchers } = store;
  const docs = () => [...videos].map(([id, data]) => ({ id, data: () => structuredClone(data) }));
  const tell = () => watchers.forEach((w) => w({ docs: docs(), metadata: { fromCache: false } }));
  window.__videos = () => Object.fromEntries(videos);
  const db = {
    collection: () => ({
      get: async () => ({ docs: docs() }),
      doc: (id) => ({ set: async (data) => { videos.set(id, structuredClone(data)); setTimeout(tell); } }),
      onSnapshot: (onChange) => { watchers.push(onChange); setTimeout(() => onChange({ docs: docs(), metadata: { fromCache: false } })); },
    }),
    doc: () => ({ get: async () => ({ exists: false, data: () => ({}) }) }),
  };
  const assets = { upload: async (file) => ({ id: "cover-" + file.name.replace(/\W/g, "") }) };

  const base64 = (bytes) => btoa(Array.from(bytes, (b) => String.fromCharCode(b)).join(""));
  const bytes = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
  // A login shell: a profile banner first, then the command's own output (desktop.js looks for its mark).
  function spawn(_shell, argv) {
    const on = { stdout: [], stderr: [], close: [], error: [] };
    let given = "";
    // `watch` never ends: like the real one, it says the store's stamp and state now and on every change.
    const watch = () => {
      let last = null;
      on.stdout.forEach((f) => f("Last login: today\n<<touro-shorts>>\n"));
      const look = async () => {
        const { out } = await window.__desk_run(["stamp"], "");
        if (out === last) return;
        last = out;
        const state = JSON.parse((await window.__desk_run(["state"], "")).out);
        on.stdout.forEach((f) => f(JSON.stringify({ ...JSON.parse(out), state }) + "\n"));
      };
      look();
      setInterval(look, 300);
    };
    const end = async () => {
      if (argv[4] === "watch") return watch();
      const { code, out, err } = await window.__desk_run(argv.slice(4), given);
      on.stdout.forEach((f) => f("Last login: today\n<<touro-shorts>>\n" + out));
      if (err) on.stderr.forEach((f) => f(err));
      on.close.forEach((f) => f(code));
    };
    return {
      stdout: { on: (_e, f) => on.stdout.push(f) },
      stderr: { on: (_e, f) => on.stderr.push(f) },
      on: (e, f) => on[e].push(f),
      stdin: { write: async (text) => { given += text; }, end },
    };
  }
  const fs = {
    readdir: (p) => window.__desk_readdir(p),
    exists: (p) => window.__desk_exists(p),
    realpath: (p) => window.__desk_realpath(p),
    readFile: async (p) => bytes(await window.__desk_readFile(p)),
    stat: async (p) => ({ size: await window.__desk_size(p) }),
    writeFile: (p, data) => window.__desk_writeFile(p, base64(data)),
    mkdir: (p) => window.__desk_mkdir(p),
    rename: (a, b) => window.__desk_rename(a, b),
  };
  const desktop = { fs, childProcess: { spawn }, app: { dock: { setIcon: async () => {} } }, install: { state: async () => "installed" } };
  // Outside the installed app the desktop API is only `install`, with the states and answers a scenario gives.
  const asked = (window.__install = []);
  const installer = seed.install && {
    state: async () => seed.install.state,
    request: async () => (asked.push("request"), seed.install.request),
    ...(seed.install.open ? { open: async () => (asked.push("open"), "opened") } : {}),
  };
  // Dictation, where the scenario gives it: each start hears seed.dictation.heard, or the viewer says no.
  const heard = { partial: [], final: [], state: [] };
  const say = (kind, e) => heard[kind].forEach((f) => f(e));
  let listening = false;
  const dictation = seed.dictation && {
    onPartial: (f) => heard.partial.push(f),
    onFinal: (f) => heard.final.push(f),
    onState: (f) => heard.state.push(f),
    active: () => listening,
    start: async () => {
      if (seed.dictation.refused) throw { code: "not_granted", message: "the viewer said no" };
      listening = true;
      say("state", { state: "listening" });
      say("partial", { text: seed.dictation.heard.slice(0, 4) });
      say("final", { text: seed.dictation.heard });
    },
    stop: async () => { listening = false; say("state", { state: "idle", reason: "stopped" }); },
  };
  // embed: the app renders the wall (wall.html) in a frame and passes it input; the wall emits answers.
  const host = {
    render: async (element, call) => {
      const frame = document.createElement("iframe");
      const heard = [];
      Object.assign(frame, { src: "/wall.html", title: "wall", __input: call.input.input, __emit: (json) => heard.forEach((f) => f(json)) });
      Object.assign(frame.style, { width: "100%", height: "100vh", border: "0" });
      element.replaceChildren(frame);
      return {
        status: "live",
        update: (next) => {
          frame.__input = next.input.input;
          (frame.contentWindow?.__inputHeard || []).forEach((f) => f(next.input.input));
        },
        onMessage: (f) => heard.push(f),
        onStatus: () => {},
        remove: () => frame.remove(),
      };
    },
  };
  const guest = {
    input: () => window.frameElement?.__input ?? null,
    onInput: (f) => (window.__inputHeard ||= []).push(f),
    emit: (json) => window.frameElement?.__emit(structuredClone(json)),
    fit: () => {},
  };
  const embed = framed ? guest : seed.embed === false ? null : host;
  // downloads: every save is said yes to and kept by name, for the test (on the top page: the wall may be framed).
  const downloads = { save: async ({ filename }) => ((window.top.__saved ||= []).push(filename), { status: "saved" }) };
  const services = { db, assets, downloads, ...(embed ? { embed } : {}), ...(dictation ? { dictation } : {}), ...(seed.desktop ? { desktop } : installer ? { desktop: { install: installer } } : {}) };
  window.claude = { use: async (name) => services[name] };
})();
