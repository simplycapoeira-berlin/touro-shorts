// The studio's backend inside its desktop app: this same page published as a claude.ai artifact and
// installed from the Claude desktop app. An artifact can't reach the local server, so this backend
// reads the data folder from disk and runs the same `touro-shorts` commands the server runs.
import { jsonLines } from "./dom.js";

const REPO_KEY = "touro-shorts-repo";
const MARK = "<<touro-shorts>>\n";
const TYPES = { mp4: "video/mp4", mov: "video/mp4", m4v: "video/mp4", jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png" };
// shortcut: a video is read whole into memory to play it, one at a time; stream it if 4K raw clips must play here
const MEDIA_LIMIT = 600 << 20;

export function savedRepo() {
  try { return localStorage.getItem(REPO_KEY) || ""; } catch { return ""; }
}

export async function connect(desktop, folder) {
  const repo = folder.trim().replace(/\/+$/, "");
  if (!(await desktop.fs.exists(`${repo}/src/touro_shorts/studio.py`))) throw new Error(`${repo} is not a touro-shorts folder`);
  try { localStorage.setItem(REPO_KEY, repo); } catch { /* remembered only for convenience */ }
  desktop.app.dock.setIcon(icon()).catch(() => {});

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

  let accepts = [], session = "", playing = null, data = `${repo}/data`;  // `state` names the real data folder
  const images = new Map();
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
    async media(path) {
      if (/\.(jpe?g|png)$/i.test(path)) {
        if (!images.has(path)) images.set(path, await blob(path));
        return images.get(path);
      }
      if ((await desktop.fs.stat(`${data}/${path}`)).size > MEDIA_LIMIT) return null;
      if (playing) URL.revokeObjectURL(playing);
      return (playing = await blob(path));
    },
    chat(message, onEvent) {
      const feed = jsonLines((event) => { session = event.session || session; onEvent(event); });
      return run(session ? ["chat", session] : ["chat"], { input: message, onOut: feed });
    },
    async upload(file) {  // the server's rules: a clip type it accepts, and never over an existing clip
      const ext = "." + file.name.split(".").pop().toLowerCase();
      if (file.name.startsWith(".") || file.name.includes("/") || !accepts.includes(ext)) return { ok: false, text: `only ${accepts.join("/")} clips` };
      const dst = `${data}/in/${file.name}`, part = `${data}/in/.${file.name}.part`;
      if (await desktop.fs.exists(dst)) return { ok: false, text: `in/${file.name} is already in the inbox` };
      await desktop.fs.mkdir(`${data}/in`, { recursive: true });
      await desktop.fs.writeFile(part, new Uint8Array(await file.arrayBuffer()));
      await desktop.fs.rename(part, dst);
      return { ok: true, text: `in/${file.name}` };
    },
    review(shoot) {  // runs until the app closes; it opens its page in the browser
      run(["review", `annotations/${shoot}.json`]).catch(() => {});
    },
  };
}

// The app's Dock icon: the brand's yellow marker under "ts" on black.
function icon() {
  const canvas = Object.assign(document.createElement("canvas"), { width: 256, height: 256 });
  const g = canvas.getContext("2d");
  g.fillStyle = "#111";
  g.fillRect(0, 0, 256, 256);
  g.fillStyle = "#f7e018";
  g.fillRect(40, 140, 176, 50);
  g.fillStyle = "#fff";
  g.font = "900 130px system-ui, sans-serif";
  g.textAlign = "center";
  g.fillText("ts", 128, 175);
  return canvas.toDataURL("image/png");
}
