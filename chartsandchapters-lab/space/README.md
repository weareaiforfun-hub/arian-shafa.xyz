# Space special edition: mock-ups

Work-in-progress mock-ups for a Charts & Chapters space special edition ("Inside the Picture").
Kept outside the wired site on purpose: nothing here is linked from the live stories yet.

| Mock-up | Folder | State |
|---|---|---|
| Make the star vanish (coronagraph) | `vanish/` | Working. Everything computed; one slot waits for Roman's real coronagraph image. |
| Catch a planet you can't see (microlensing) | `microlens/` | Working. Everything computed live (lens equation + ray shooting, checked in `microlens/model/`); one slot waits for Roman's real image of the Milky Way's centre. |
| Bend the light (galaxy-cluster lensing) | not started | Needs Roman's Abell 3128 image. |
| Step into the deep field | not started | Needs the Hubble Ultra Deep Field image and the MUSE redshift catalogue. |

Real images and catalogues can't be downloaded from this environment until these hosts are allowed
in the cloud environment's network settings (see the Back home board, 11 December):
science.nasa.gov, assets.science.nasa.gov, www.stsci.edu, stsci-opo.org, esahubble.org,
cdn.esahubble.org, cdsarc.cds.unistra.fr.

Run a mock-up locally: `python3 -m http.server` in its folder, then open http://localhost:8000/.
(The coronagraph fetches its data file, so opening its index.html straight from disk will not work.)
