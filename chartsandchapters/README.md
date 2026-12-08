# Charts & Chapters

Interactive data stories, published at https://chartsandchapters.arian-shafa.xyz/

This folder is a complete static website: no build step, no server code, nothing loaded from other websites.

- `index.html`: home page with the three stories
- `<story>/index.html`: page shell; `<story>/page.html`: the story itself; data files sit beside it
- `assets/runtime.js`: loads a story's markup and data and runs its charts
- `assets/d3.min.js`: D3 7.9.0 (ISC licence, see `assets/D3-LICENSE.txt`)
- `CNAME`: tells GitHub Pages to serve this site at chartsandchapters.arian-shafa.xyz

`<story>/page.html` is the same markup as that story's live dashboard; keep the two in step.

## Onboarding and help: yes
First visit to the home page: three welcome slides, then an optional five-step spotlight tour. The **?** on every page opens a drawer with "What is this?", "What can I do?" (every feature with a working **Show me**) and "Your data"; the home page's ? also replays the tour and the welcome. In the same change as any user-visible feature, update its entry in that page's `window.CC_HELP` block (`index.html` for the home page, `<story>/index.html` for a story): `features` (with a Show me `target` that exists on screen), `tour`/`slides` on the home page if it changes what the site is, and keep the "Your data" text in `assets/help.js` true. The help code itself is `assets/help.js` and `assets/help.css`.

## Home screen and offline: yes
`manifest.webmanifest`, icons and `sw.js` make the site installable. The ? → What is this? shows one-tap install where the browser offers it, and the steps for iPhone, Android and desktop otherwise. `sw.js` keeps the site's files: pages fresh when online and saved when not; "Save all stories" (automatic when opened from the home screen) stores every story. **After changing any file, give `V` in `sw.js` a new value** (any string): that is how visitors get the update, and people who saved the stories keep them offline. Also add new files to `ALL` in `sw.js` (and to `CORE` if the home page needs them).
