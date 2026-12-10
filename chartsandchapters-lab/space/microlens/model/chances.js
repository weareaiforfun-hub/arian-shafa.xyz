// chance that a random path across the Einstein ring shows the planet: max |A/A0 - 1| above thresholds
const M = require('../lens-engine.js');
const [name, q, n, seed] = [process.argv[2], +process.argv[3], +process.argv[4], +process.argv[5]];
let st = seed >>> 0; const rnd = () => { st = (st * 1664525 + 1013904223) >>> 0; return st / 4294967296; };
const L = M.Lens(q, 1.3), th = [0.01, 0.02, 0.05, 0.10], hits = th.map(() => 0);
const t0 = Date.now();
for (let i = 0; i < n; i++) {
  const a = 2 * Math.PI * rnd(), b = 2 * rnd() - 1;      // direction, signed miss distance
  const cx = -b * Math.sin(a), cy = b * Math.cos(a);
  const r = M.lightCurve(L, { rho: 0.0014, angle: a, cx, cy, U: 1.6 });
  let mx = 0; for (const p of r.pts) { const d = Math.abs(p[1] / p[2] - 1); if (d > mx) mx = d; }
  th.forEach((t, k) => { if (mx > t) hits[k]++; });
}
console.log(JSON.stringify({ name, n, hits, ms: Date.now() - t0 }));
