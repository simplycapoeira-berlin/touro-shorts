// The chat: what the user and Claude say, the tools Claude runs, and the mic.
import { $, el } from "./dom.js";
import { player } from "./views.js";

const RENDER = /projects\/[\w.-]+\/out\/[\w.-]+\.(mp4|jpe?g|png)/g;  // Claude names renders by repo path (studio.py's brief)

export function say(backend, who, text) {
  const line = el("div", { className: "msg " + who, textContent: text });
  for (const path of new Set(text.match(RENDER) || [])) line.append(player(backend, path));
  $("#log").append(line);
  line.scrollIntoView({ block: "end" });
}

const tool = (text) => {
  const line = el("div", { className: "tool", textContent: "↳ " + text });
  $("#log").append(line);
  line.scrollIntoView({ block: "end" });
};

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
    try {
      await backend.chat(message, (e) => (e.text ? say(backend, "claude", e.text) : e.tool && tool(e.tool)));
    } catch (error) {
      tool("Chat failed: " + error.message);
    }
    busy = false;
    $("#send").disabled = false;
    $("#status").textContent = "";
    done();
  };
}

// Talk instead of typing, where the browser can listen; the mic stays hidden where it can't.
export function mic() {
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Speech) return;
  const listen = Object.assign(new Speech(), { continuous: true, interimResults: true });
  const button = $("#mic");
  listen.onresult = (e) => { $("#text").value = [...e.results].map((r) => r[0].transcript).join(" "); };
  listen.onend = () => button.setAttribute("aria-pressed", "false");
  button.hidden = false;
  button.onclick = () => {
    if (button.getAttribute("aria-pressed") === "true") return listen.stop();
    listen.start();
    button.setAttribute("aria-pressed", "true");
  };
}
