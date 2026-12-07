# Charts & Chapters

Interactive data stories, published at https://chartsandchapters.arian-shafa.xyz/

This folder is a complete static website: no build step, no server code, nothing loaded from other websites.

- `index.html`: home page with the three stories
- `<story>/index.html`: page shell; `<story>/page.html`: the story itself; data files sit beside it
- `assets/runtime.js`: loads a story's markup and data and runs its charts
- `assets/d3.min.js`: D3 7.9.0 (ISC licence, see `assets/D3-LICENSE.txt`)
- `CNAME`: tells GitHub Pages to serve this site at chartsandchapters.arian-shafa.xyz

Generated from the dashboard sources, so change those and regenerate rather than editing the story files by hand.
