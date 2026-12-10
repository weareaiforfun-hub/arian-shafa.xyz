const M = require('../lens-engine.js');
const fs = require('fs');
const s = +(process.argv[2] || 1.3), xc = s - 1 / s, ang = Math.PI / 6, rho = 0.0014, tE = 30;
const out = { s, ang, rho, tE, planets: {} };
for (const [name, q] of [['earth', 6e-6], ['neptune', 1.03e-4], ['jupiter', 1.91e-3]]) {
  const L = M.Lens(q, s);
  const d = +(process.argv[3] || 0);
  // path through (xc, 0) shifted by d across: closest point to the host
  const px = xc - d * Math.sin(ang), py = d * Math.cos(ang);
  const t = px * Math.cos(ang) + py * Math.sin(ang);
  const cx = px - t * Math.cos(ang), cy = py - t * Math.sin(ang);
  const t0 = process.hrtime.bigint();
  const r = M.lightCurve(L, { rho, angle: ang, cx, cy, U: 1.6 });
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  const pts = r.pts;
  let best = 0, ub = 0;
  for (const p of pts) { const dv = p[1] / p[2] - 1; if (Math.abs(dv) > Math.abs(best)) { best = dv; ub = p[0]; } }
  const span = th => { const o = pts.filter(p => Math.abs(p[1] / p[2] - 1) > th); return o.length ? ((o[o.length - 1][0] - o[0][0]) * tE * 24) : 0; };
  console.log(`${name.padEnd(8)} ${pts.length} pts, work ${r.work}, ${ms.toFixed(0)} ms, windows ${JSON.stringify(r.windows.map(w => w.map(x => +x.toFixed(3))))}; peak ${(best * 100).toFixed(1)}% at day ${(ub * tE).toFixed(2)}; span >1% ${span(0.01).toFixed(1)} h, >5% ${span(0.05).toFixed(1)} h, >10% ${span(0.1).toFixed(1)} h; u0 ${Math.hypot(cx, cy).toFixed(3)}`);
  out.planets[name] = { q, cx, cy, pts, windows: r.windows };
}
fs.writeFileSync(`lc_s${s}_d${process.argv[3] || 0}.json`, JSON.stringify(out));
