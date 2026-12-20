// The app's backend when `touro-shorts studio` serves the page: plain requests to 127.0.0.1.
import { jsonLines } from "./dom.js";

const JSON_BODY = { "Content-Type": "application/json" };  // the server refuses anything else (no foreign forms)

export const state = async () => (await fetch("/state", { cache: "no-store" })).json();

export const media = async (path) => "/file/" + encodeURIComponent(path);

export async function chat(message, onEvent) {
  const res = await fetch("/chat", { method: "POST", headers: JSON_BODY, body: JSON.stringify({ message }) });
  const reader = res.body.getReader(), decode = new TextDecoder(), feed = jsonLines(onEvent);
  for (let part = await reader.read(); !part.done; part = await reader.read()) feed(decode.decode(part.value, { stream: true }));
}

export async function upload(file) {
  const res = await fetch("/upload/" + encodeURIComponent(file.name), { method: "PUT", headers: JSON_BODY, body: file });
  return { ok: res.ok, text: await res.text() };
}

export const review = (shoot) => fetch("/review", { method: "POST", headers: JSON_BODY, body: JSON.stringify({ shoot }) });

// A step the page starts itself (share, drop, push, slice, segment, collect); the server says why one stopped.
export async function step(name, args) {
  const res = await fetch("/step", { method: "POST", headers: JSON_BODY, body: JSON.stringify({ name, args: args.map(String) }) });
  return { ok: res.ok, text: await res.text() };
}

// Claude Code's own sign-in on this computer; it answers once the user has signed in in the browser.
export async function login() {
  const res = await fetch("/login", { method: "POST", headers: JSON_BODY, body: "{}" });
  return { ok: res.ok, text: await res.text() };
}
