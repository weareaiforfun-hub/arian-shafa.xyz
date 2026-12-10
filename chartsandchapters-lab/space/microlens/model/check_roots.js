const { Lens } = require('../lens-engine.js');
const cases = require('./ref.json');
let worst = 0, badA = 0, badN = 0;
for (const c of cases) { const r = Lens(c.q, c.s).mag([c.x, c.y]); const rel = Math.abs(r.A - c.A) / c.A; worst = Math.max(worst, rel); if (rel > 1e-6) badA++; if (r.n !== 3 && r.n !== 5) badN++; }
console.log(`cold: ${cases.length} cases, magnification mismatches ${badA}, impossible image counts ${badN}, worst rel diff ${worst.toExponential(2)}`);
for (const q of [6e-6, 1e-4, 1.9e-3]) {
  const L = Lens(q, 1.15); const counts = {}; const t0 = Date.now();
  for (let i = 0; i < 20000; i++) { const u = -1.6 + 3.2 * i / 19999; const r = L.mag([0.28 + u * 0.866, u * 0.5]); counts[r.n] = (counts[r.n] || 0) + 1; }
  console.log('path through the planetary caustic, q', q, JSON.stringify(counts), (Date.now() - t0) / 20, 'us/point');
}
