// The friends' wall on its own (wall.html): the Share list, read-only, with no access to any computer, so it
// can be shared by invitation (decisions/sharing.md). The editing app manages the list in its own database;
// a scheduled sync copies it here (.claude/skills/sync-wall), since two artifacts can't share data.
import { share } from "./share.js";

const app = { page: "share", friend: true, checked: false, data: { projects: [] } };
let view = share(app);
view();
if (window.claude) {
  const [db, assets, downloads] = await Promise.all(["db", "assets", "downloads"].map((name) => window.claude.use(name).catch(() => null)));
  Object.assign(app, { db, assets, downloads, checked: true });
  view = share(app);
  view();
} else {
  app.checked = true;
  view();
}
