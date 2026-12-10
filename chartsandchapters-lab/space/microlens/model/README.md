# Microlensing model: "Catch a planet you can't see"

The page computes everything live with `../lens-engine.js`. These scripts check that engine and produce the
numbers the page quotes. Run them from this folder.

## The event

A red dwarf of 0.5 solar masses at 6 kpc lenses a sun-like star at 8 kpc in the Galactic bulge.

| quantity | value |
|---|---|
| Einstein radius | θE = 0.41 mas; 2.47 AU at the lens |
| crossing time | tE = 30 days |
| far star's radius | ρ = 0.0014 θE (1 solar radius at 8 kpc) |
| limb darkening | linear, u = 0.5 |
| planet's separation | s = 1.3 θE (3.2 AU projected), so all three planets have a separate planetary caustic at s − 1/s = 0.53 |
| planet / star mass ratio | Earth 6.0e-6, Neptune 1.03e-4, Jupiter 1.91e-3 |
| path | at 30° to the star–planet axis, through the caustic's centre |

## Method

- Point-source images come from the fifth-degree polynomial (Witt 1990). It is solved by Aberth–Ehrlich
  iteration and then polished with Newton steps on the lens equation itself.
- Finite source:
  - Where the planet changes the brightness by more than 0.05%, three rows of point-source samples
    (on the path, and ρ to either side) estimate the curvature of the magnification across the star.
  - Where that curvature is large, the star's disk is done by inverse ray shooting. Lens-plane cells that map
    near the track are found by flood fill from the images and shot at 16 × 16 rays per cell.
  - Elsewhere a quadrupole correction is used (Gould 2008).
- The star alone (no planet) is the exact finite-source single lens: a one-dimensional integral per ring of a
  limb-darkened disk.

## Checks

| script | what it checks | result |
|---|---|---|
| `python3 check_roots.py`, then `node check_roots.js` | Magnifications against numpy.roots on the same polynomial | 60/60 cases agree (worst relative difference 2.8e-7); only 3 or 5 images ever |
| `node curves.js 1.3`, then `python3 check_rays.py earth neptune` | Finite-source light curves against brute-force ray shooting over whole lens-plane boxes, written separately in numpy | agree within 0.08% (Earth) and 0.06% (Neptune) over the flicker |
| — | Convergence when rays per cell go from 8² to 24² | changes stay under 0.3% |

## Chances (`node chances.js <planet> <q> <paths> <seed>`)

These are random paths across the Einstein ring: direction uniform, miss distance uniform in [−1, 1] θE. Each
light curve is computed in full. The table gives the fraction whose flicker reaches the threshold.

| planet | paths | ≥1% | ≥5% | ≥10% |
|---|---|---|---|---|
| Earth | 6,000 | 3.2% | 1.1% (about 1 in 90) | 0.9% |
| Neptune | 2,000 | 20% | 6.4% (about 1 in 16) | 3.5% |
| Jupiter | 2,000 | 48% | 30% (about 3 in 10) | 25% |

Raw counts are in `chances.json`.

## Flicker on the page's path

| planet | peak | above 10% | above 5% | above 1% |
|---|---|---|---|---|
| Earth | +69% | 4 h | 8 h | 24 h |
| Neptune | +113% | 16 h | 36 h | 98 h |
| Jupiter | +248% | 67 h | 149 h | 360 h |
