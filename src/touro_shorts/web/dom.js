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
