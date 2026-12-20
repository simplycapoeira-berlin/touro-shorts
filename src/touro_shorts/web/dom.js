// The small DOM helpers every page shares.
export const $ = (sel, root = document) => root.querySelector(sel);

export function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k.includes("-") ? e.setAttribute(k, v) : (e[k] = v);  // aria-* are attributes
  e.append(...kids);
  return e;
}

export const fileName = (path) => path.split("/").pop();

// One JSON object per line, from a stream that arrives in pieces cut anywhere.
export function jsonLines(onValue) {
  let rest = "";
  return (piece) => {
    const lines = (rest + piece).split("\n");
    rest = lines.pop();
    for (const line of lines) if (line.trim()) onValue(JSON.parse(line));
  };
}

// What didn't work and why, in a light red box: a failure never looks like nothing happened
// (PRODUCT.md, principle 8). `why` is the reason in plain words; actions are buttons that help.
export function alertBox(what, why = "", ...actions) {
  const close = el("button", { type: "button", className: "close", textContent: "×", "aria-label": "Close", onclick: () => box.remove() });
  const box = el("div", { className: "problem", role: "alert" }, el("strong", { textContent: what }), ...(why ? [el("span", { textContent: why })] : []), ...actions, close);
  return box;
}

// The page's own box, under the top bar, until it is closed or the next try works.
export const problem = (...args) => $("#problems")?.replaceChildren(alertBox(...args));
export const solved = () => $("#problems")?.replaceChildren();
