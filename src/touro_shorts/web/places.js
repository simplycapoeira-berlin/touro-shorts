// Where the person has been: the app's own Back button and each page's scroll, so going back lands where
// they were. The installed app has no browser bar, and history.back() inside a claude.ai frame could leave
// the app, so the page keeps its own trail of places (#hashes). The browser's back (where it can tell,
// by the Navigation API) walks the same trail as this button.
const trail = [], scrolls = new Map();
let here = location.hash || "#ingest", returning = false, traversing = false;
window.navigation?.addEventListener("navigate", (e) => { traversing = e.navigationType === "traverse"; });

const scroller = () => document.querySelector("#work");

// Call on every hashchange, before drawing; true when the move went back.
export function moved() {
  scrolls.set(here, [scroller().scrollTop, scrollY]);  // the wide layout scrolls #work, the narrow one the page
  const next = location.hash || "#ingest", back = next === trail.at(-1) && (returning || traversing);
  returning = traversing = false;
  if (back) trail.pop();
  else if (next !== here) trail.push(here);
  here = next;
  return back;
}

// After drawing: back where the person was on that page, or at the top of a new one.
export function settle(back) {
  const [work, page] = (back && scrolls.get(here)) || [0, 0];
  scroller().scrollTop = work;
  scrollTo(0, page);
}

export const behind = () => trail.at(-1) || "";

export function back() {
  if (!trail.length) return;
  returning = true;
  location.hash = trail.at(-1);
}
