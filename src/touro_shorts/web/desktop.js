// The studio's backend inside its desktop app: this same page published as a claude.ai artifact and
// installed from the Claude desktop app. An artifact can't reach the local server, so this backend
// reads the store from disk and runs the same `touro-shorts` commands the server runs.
import { jsonLines } from "./dom.js";

const REPO_KEY = "touro-shorts-repo";
const MARK = "<<touro-shorts>>\n";
const TYPES = { mp4: "video/mp4", mov: "video/mp4", m4v: "video/mp4", jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png" };
// A video is read whole into memory to play it, and the desktop app refuses big reads (EFBIG): raw
// footage and anything over this plays from its small preview (review.preview), made once.
const DIRECT = 32 << 20;
const PLAYING = 4;  // videos kept in memory at once: a few segments of one clip play side by side
// The disk's error codes in plain words (the code stays at the end, for whoever fixes it).
const SAYS = {
  ENOENT: "the file isn't on this computer: Google Drive may still be downloading it, or it was moved",
  EFBIG: "the file is too big for the app to read",
  EACCES: "this computer doesn't let the app read the file",
  EPERM: "the app isn't allowed to read files: allow full access in the app's Permissions",
};
const plain = (error) => {
  const code = (error.message.match(/^E[A-Z]+/) || [""])[0];
  return new Error(code in SAYS ? `${SAYS[code]} (${code})` : error.message);
};

export function savedRepo() {
  try { return localStorage.getItem(REPO_KEY) || ""; } catch { return ""; }
}

// The repo, looked for once in the home folder (three levels down, not hidden folders or media
// libraries), so most people never type a path.
const SKIP = new Set(["Library", "Applications", "Movies", "Music", "Pictures", "node_modules"]);
export async function findRepo(desktop) {
  let level = ["~"];
  for (let depth = 0; depth < 4 && level.length; depth++) {
    const below = [];
    for (const folder of level) {
      const entries = await desktop.fs.readdir(folder).catch(() => []);
      for (const e of entries) {
        if (!e.isDirectory || e.name.startsWith(".") || SKIP.has(e.name)) continue;
        const path = `${folder}/${e.name}`;
        if (e.name === "touro-shorts" && (await desktop.fs.exists(`${path}/src/touro_shorts/studio.py`))) return desktop.fs.realpath(path);
        below.push(path);
      }
    }
    level = below;
  }
  return "";
}

export async function connect(desktop, folder) {
  const repo = folder.trim().replace(/\/+$/, "");
  if (!(await desktop.fs.exists(`${repo}/src/touro_shorts/studio.py`))) throw new Error(`${repo} is not a touro-shorts folder`);
  try { localStorage.setItem(REPO_KEY, repo); } catch { /* remembered only for convenience */ }

  // A login shell, so uv and claude are on PATH as in the user's terminal; arguments never pass through a shell string.
  // Its profile may print a banner first, so the command's own output starts after MARK.
  const run = (args, { input = "", onOut } = {}) => new Promise((resolve, reject) => {
    const child = desktop.childProcess.spawn("/bin/bash", ["-lc", `printf '${MARK}'; cd "$1" && shift && exec uv run touro-shorts "$@"`, "touro-shorts", repo, ...args]);
    let out = "", err = "", head = "";
    child.stdout.on("data", (piece) => {
      if (head !== null) {
        head += piece;
        if (!head.includes(MARK)) return;
        [piece, head] = [head.slice(head.indexOf(MARK) + MARK.length), null];
      }
      out += piece;
      onOut?.(piece);
    });
    child.stderr.on("data", (piece) => { err += piece; });
    child.on("error", reject);
    child.on("close", (code) => (code === 0 ? resolve(out) : reject(new Error(err.trim().split("\n").pop() || `touro-shorts ${args[0]} failed`))));
    child.stdin.write(input).then(() => child.stdin.end());
  });

  let accepts = [], session = "", data = `${repo}/data`;  // `state` names the real data folder
  const images = new Map(), playing = new Map();  // videos read into memory, oldest first
  const blob = async (path) => {
    const bytes = await desktop.fs.readFile(`${data}/${path}`);
    return URL.createObjectURL(new Blob([bytes], { type: TYPES[path.split(".").pop().toLowerCase()] }));
  };

  return {
    onDemand: true,  // tiles load a video only when asked: each one is read into memory
    async state() {
      const found = JSON.parse(await run(["state"]));
      [accepts, data] = [found.accepts, found.data];
      return found;
    },
    async media(path, saying = () => {}) {
      try {
        if (/\.(jpe?g|png)$/i.test(path)) {
          if (!images.has(path)) images.set(path, await blob(path));
          return images.get(path);
        }
        let file = path;
        if (path.startsWith("bronze/") || (await desktop.fs.stat(`${data}/${path}`)).size > DIRECT) {
          saying("Making a small copy to play here (once per clip, up to a minute)…");
          file = (await run(["preview", path])).trim().split("\n").pop();
        }
        if (!playing.has(file)) {
          playing.set(file, await blob(file));
          if (playing.size > PLAYING) {  // the oldest goes: a segment playing beside another keeps its video
            const [old, url] = playing.entries().next().value;
            playing.delete(old);
            URL.revokeObjectURL(url);
          }
        }
        return playing.get(file);
      } catch (error) {
        throw plain(error);
      }
    },
    open: (path) => desktop.shell.openPath(`${data}/${path}`).catch((error) => { throw plain(error); }),  // the Mac's own player
    chat(message, onEvent) {
      const feed = jsonLines((event) => { session = event.session || session; onEvent(event); });
      return run(session ? ["chat", session] : ["chat"], { input: message, onOut: feed });
    },
    async upload(file) {  // the server's rules: a clip type it accepts, and never over an existing clip
      const ext = "." + file.name.split(".").pop().toLowerCase();
      if (file.name.startsWith(".") || file.name.includes("/") || !accepts.includes(ext)) return { ok: false, text: `only ${accepts.join("/")} clips` };
      const dst = `${data}/bronze/inbox/${file.name}`, part = `${data}/bronze/inbox/.${file.name}.part`;
      if (await desktop.fs.exists(dst)) return { ok: false, text: `bronze/inbox/${file.name} is already in the inbox` };
      await desktop.fs.mkdir(`${data}/bronze/inbox`, { recursive: true });
      await desktop.fs.writeFile(part, new Uint8Array(await file.arrayBuffer()));
      await desktop.fs.rename(part, dst);
      return { ok: true, text: `bronze/inbox/${file.name}` };
    },
    step(name, args) {  // the same commands as the server's buttons, each recorded as a job
      return run([name, ...args.map(String)]).then((text) => ({ ok: true, text }), (error) => ({ ok: false, text: error.message }));
    },
    login() {  // Claude Code's own sign-in: it opens the browser and answers once the user signed in
      return run(["login"]).then((text) => ({ ok: true, text }), (error) => ({ ok: false, text: error.message }));
    },
    watch(onChange) {  // one `touro-shorts watch` for the window's life: a line, with the state, whenever the store changes
      let first = true;
      const told = ({ state }) => {
        if (first) first = false;
        else onChange(state);  // the page draws it as it is, without starting another process
      };
      run(["watch"], { onOut: jsonLines(told) }).catch(() => {});  // gone: results show after each step and chat
    },
    review(shoot) {  // runs until the app closes; it opens its page in the browser
      run(["review", `annotations/${shoot}.json`]).catch(() => {});
    },
  };
}

// The app's icon, on the Desktop, in Applications and in the Dock: the Simplesmente Capoeira logo.
// Set on every load, as the desktop app asks, so an install made before a repo is connected gets it too.
export async function setIcon(desktop) {
  const png = await (await fetch(new URL("./logo.png", import.meta.url))).blob();
  const url = await new Promise((done) => Object.assign(new FileReader(), { onload: (e) => done(e.target.result) }).readAsDataURL(png));
  return desktop.app.dock.setIcon(url);
}
