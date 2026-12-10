# Space special edition: mock-ups

Work-in-progress mock-ups for a Charts & Chapters space special edition ("Inside the Picture").
Kept outside the wired site on purpose: nothing here is linked from the live stories yet.

| Mock-up | Folder | State |
|---|---|---|
| Make the star vanish (coronagraph) | `vanish/` | Working. Everything computed; one slot waits for Roman's real coronagraph image. |
| Bend the light (gravitational lensing, microlensing) | not started | Needs Roman's Abell 3128 and Galactic Center images. |
| Step into the deep field | not started | Needs the Hubble Ultra Deep Field image and the MUSE redshift catalogue. |

Real images and catalogues can't be downloaded from this environment until these hosts are allowed
in the cloud environment's network settings (see the Back home board, 11 December):
science.nasa.gov, assets.science.nasa.gov, www.stsci.edu, stsci-opo.org, esahubble.org,
cdn.esahubble.org, cdsarc.cds.unistra.fr.

Run a mock-up locally: `python3 -m http.server` in its folder, then open http://localhost:8000/.
(It fetches its data file, so opening index.html straight from disk will not work.)
