# The review page opens itself in the browser

- **Date:** 2026-12-04
- **Requested by:** project owner
- **Area:** process

## Feedback

"Create this app for me so that I open in the browser." Starting the page failed with "Address
already in use": port 8765 was taken by another app on the same machine.

## Decision

`touro-shorts review` opens the page in the default browser by itself, so nobody copies an address.
The default port is 8771; when it is taken, the page takes any free port instead of failing (the
browser is opened at the right address either way). A double-click launcher (a `.command` file
that runs `review` on the newest shoot) lives on each user's own Desktop, never in the repo,
because it holds machine-specific paths.
