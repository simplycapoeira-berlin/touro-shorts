// The chat: what the user and Claude say, the tools Claude runs, and the mic.
import { $, el, fileName, problem } from "./dom.js";
import { player } from "./views.js";

const RENDER = /gold\/[\w.-]+\/[\w.-]+\.(mp4|jpe?g|png)/g;  // Claude names renders by store path (studio.py's brief)

// Claude names a render before it is made too ("I'll render it as …-v3.mp4"): that one waits in the
// chat, saying so, and plays there once the store has it (`arrived`), never a "can't open" error.
let made = new Set();
const waiting = new Map();  // path -> its box in the chat

export function arrived(backend, paths) {
  made = new Set(paths);
  for (const [path, box] of waiting) {
    if (!made.has(path)) continue;
    box.replaceWith(player(backend, path));
    waiting.delete(path);
  }
}

export function say(backend, who, text) {
  const line = el("div", { className: "msg " + who, textContent: text });
  for (const path of new Set(text.match(RENDER) || [])) {
    if (made.has(path)) { line.append(player(backend, path)); continue; }
    const box = el("div", { className: "media waiting" }, el("p", { className: "empty", textContent: `${fileName(path)} isn't made yet: it plays here once it's in gold.` }));
    waiting.set(path, box);
    line.append(box);
  }
  $("#log").append(line);
  line.scrollIntoView({ block: "end" });
}

const tool = (text) => {
  const line = el("div", { className: "tool", textContent: "↳ " + text });
  $("#log").append(line);
  line.scrollIntoView({ block: "end" });
};

// Claude is signed out on this computer: one button runs its sign-in, which opens the browser.
function signIn(backend, text) {
  const button = el("button", { className: "ask", type: "button", textContent: "Sign in to Claude" });
  button.onclick = async () => {
    Object.assign(button, { disabled: true, textContent: "Finish signing in in your browser…" });
    const { ok, text: why } = await backend.login().catch((error) => ({ ok: false, text: error.message }));
    if (ok) return button.replaceWith(el("p", { textContent: "Signed in. Send your message again." }));
    Object.assign(button, { disabled: false, textContent: "Sign in to Claude" });
    tool("Sign-in failed: " + why);
    problem("Signing Claude in didn't work", `${why}. You can also open Terminal, type claude, then /login.`);
  };
  const line = el("div", { className: "msg claude", textContent: text }, button);
  $("#log").append(line);
  line.scrollIntoView({ block: "end" });
}

// Sends one message at a time; `done` runs after each answer (the page reloads what changed on disk).
export function chat(backend, done) {
  let busy = false;
  return async function send(message) {
    message = message.trim();
    if (!message || busy) return;
    busy = true;
    $("#send").disabled = true;
    $("#text").value = "";
    $("#status").textContent = "Claude is working…";
    say(backend, "me", message);
    const failed = (why) => {
      tool("Chat failed: " + why);
      problem("The chat with Claude failed", `${why}. Is Claude Code installed and signed in on this computer (\`claude\` in a terminal)?`);
    };
    try {
      await backend.chat(message, (e) => (e.error ? failed(e.error) : e.login ? signIn(backend, e.text) : e.text ? say(backend, "claude", e.text) : e.tool && tool(e.tool)));
    } catch (error) {
      failed(error.message);
    }
    busy = false;
    $("#send").disabled = false;
    $("#status").textContent = "";
    done();
  };
}

// Talk instead of typing. Inside Claude the platform's dictation listens (claude.ai and the Claude
// desktop app's main window); a page served by `touro-shorts studio` uses the browser's own speech.
// Anywhere else the mic stays hidden: the installed app's window gets neither, and its browser speech
// fails silently (no speech service in the desktop app), so there the Mac's own dictation is the way.
export async function mic() {
  const button = $("#mic"), text = $("#text"), hint = text.placeholder;  // a live guess shows there
  const pressed = (on) => button.setAttribute("aria-pressed", String(on));
  const stop = (why) => { pressed(false); if (why) { button.hidden = true; problem("The mic can't listen", why); } };
  const dictation = window.claude && (await window.claude.use("dictation").catch(() => null));
  if (dictation) {
    dictation.onPartial(({ text: guess }) => { text.placeholder = guess || hint; });
    dictation.onFinal(({ text: words }) => { text.value = (text.value + words).trimStart(); text.placeholder = hint; });
    dictation.onState(({ state, reason }) => (state === "idle" ? stop(DICTATION_GONE[reason]) : pressed(true)));
    button.hidden = false;
    button.onclick = () => (dictation.active() ? dictation.stop() : dictation.start()).catch((e) => stop(DICTATION_GONE[e.code]));
    return;
  }
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Speech || window.claude) return;
  const listen = Object.assign(new Speech(), { continuous: true, interimResults: true });
  let before = "";  // what was typed before listening; the words follow it
  listen.onresult = (e) => { text.value = (before + " " + [...e.results].map((r) => r[0].transcript).join(" ")).trim(); };
  listen.onerror = (e) => stop(SPEECH_GONE[e.error]);
  listen.onend = () => pressed(false);
  button.hidden = false;
  button.onclick = () => {
    if (button.getAttribute("aria-pressed") === "true") return listen.stop();
    before = text.value;
    listen.start();
    pressed(true);
  };
}

const TYPE = " Type instead, or use the Mac's own dictation (press Fn twice).";
const DICTATION_GONE = { not_granted: "The mic is off for this app." + TYPE, unavailable: "Dictation isn't offered here." + TYPE };
const SPEECH_GONE = { "not-allowed": "The browser blocks the mic." + TYPE, "service-not-allowed": "This browser can't listen." + TYPE, network: "This browser's speech service can't be reached." + TYPE };
