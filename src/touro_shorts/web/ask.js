// Asking Claude: the app has no chat of its own. A button copies its request, and the user pastes it in their
// Claude project, where Claude has its full tools, memory and threads (decisions/process.md).
import { $, el } from "./dom.js";

const COPIED = "Copied: paste it to Claude in your project.";

// Copies the request; where the page may not write to the clipboard, shows it selected, to copy by hand.
export async function ask(text) {
  const copied = await navigator.clipboard.writeText(text).then(() => true, () => false);
  if (copied) return void ($("#status").textContent = COPIED);
  const box = el("textarea", { value: text, readOnly: true, "aria-label": "Request for Claude" });
  const dialog = el("dialog", { className: "request" }, el("h2", { textContent: "Copy this to Claude in your project" }), box,
    el("form", { method: "dialog" }, el("button", { className: "ask", textContent: "Close" })));
  dialog.onclose = () => dialog.remove();
  document.body.append(dialog);
  dialog.showModal();
  box.select();
}

// The page's own requests, under the work area: [label, request] each.
export function requests(list) {
  const button = ([label, text]) => el("button", { className: "ask", type: "button", textContent: label, title: text, onclick: () => ask(text) });
  $("#asks").replaceChildren(...(list.length ? [el("span", { textContent: "Copy a request for Claude:" }), ...list.map(button)] : []));
}
