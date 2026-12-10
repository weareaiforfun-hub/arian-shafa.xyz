# Optics model behind "Make the star vanish"

Python reference for the page's optics. The page itself (`../cgi-engine.js`) only runs the forward
model; the deformable-mirror shapes for each round of dark-hole digging are computed here and
shipped in `../cgi-data.json`.

- `cgi_model.py`: the model. Roman-like aperture (2.4 m class, 30% central obscuration, six struts in
  three pairs), phase and amplitude errors (3.7 nm RMS wavefront, 0.4% amplitude), two deformable
  mirrors with 24 x 24 Gaussian actuators (DM2 at a Fresnel distance of lambda z / D^2 = 0.01),
  a hard occulting spot of 2.6 lambda/D, a Lyot stop (outer 0.86 D, inner 0.40 D, thick struts),
  and a 3 to 9 lambda/D dark hole. Single wavelength, 575 nm. 128 x 128 grid, 4 pixels per lambda/D.
- `efc.py`: digs the dark hole with electric field conjugation, re-linearised every round.
  `python3 efc.py final iters=18` writes `efc_final.npz` (about a minute on 4 cores).
- `export.py`: checks the rounds, builds the drift pattern (a fixed mix of low-order Zernike terms,
  normalised to 1 pm RMS) and writes `../cgi-data.json` (centred 37 x 37 crops of the pupil maps,
  float32, plus every round's mirror commands).

Results (mean contrast in the dark hole): 7.9e-5 with flat mirrors, 5.3e-9 after 6 rounds,
9.3e-11 after 12, 3.8e-11 after 18. The JavaScript engine reproduces these to 5 significant figures.
Drift at the final state: 10 pm 4.0e-11, 100 pm 2.0e-10, 300 pm 1.5e-9, 1 nm 1.6e-8.

Simplifications, on purpose: one wavelength; a plain Lyot coronagraph instead of Roman's hybrid
Lyot masks; idealised actuators; no polarisation, vibration, noise or probing (the electric field is
taken as known, where the real instrument estimates it with pairwise probes).
