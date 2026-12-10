/* Catch a planet you can't see: microlensing engine.
   A star (mass 1/(1+q)) at the origin and a planet (mass q/(1+q)) at (s, 0), in units of the
   Einstein radius of the pair. For a background star at zeta, the images z solve the lens equation
     zeta = z - m1 / conj(z - z1) - m2 / conj(z - z2),
   which becomes a fifth-degree complex polynomial (Witt 1990). Roots by Aberth-Ehrlich iteration,
   warm-started from the previous point. Magnification = sum over true images of 1 / |det J|. */
(function (root) {
  'use strict';

  // complex numbers as [re, im]
  const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
  const mul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
  const div = (a, b) => { const d = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d]; };
  const conj = a => [a[0], -a[1]];
  const sc = (a, k) => [a[0] * k, a[1] * k];
  const abs2 = a => a[0] * a[0] + a[1] * a[1];

  // polynomials: arrays of complex coefficients, lowest power first
  function pmul(p, q) {
    const r = []; for (let i = 0; i < p.length + q.length - 1; i++) r.push([0, 0]);
    for (let i = 0; i < p.length; i++) for (let j = 0; j < q.length; j++) r[i + j] = add(r[i + j], mul(p[i], q[j]));
    return r;
  }
  function padd(p, q) { const n = Math.max(p.length, q.length), r = []; for (let i = 0; i < n; i++) r.push(add(p[i] || [0, 0], q[i] || [0, 0])); return r; }
  const pscale = (p, c) => p.map(x => mul(x, c));

  function Lens(q, s) {
    const m1 = 1 / (1 + q), m2 = q / (1 + q), z1 = [0, 0], z2 = [s, 0];
    // D(z) = (z - z1)(z - z2); with z1 = 0 and z2 = s real
    const D = pmul([sc(z1, -1), [1, 0]], [sc(z2, -1), [1, 0]]);
    function coeffs(zeta) {
      const zb = conj(zeta);
      // N(z) = conj(zeta) D + m1 (z - z2) + m2 (z - z1)
      const N = padd(padd(pscale(D, zb), pscale([sc(z2, -1), [1, 0]], [m1, 0])), pscale([sc(z1, -1), [1, 0]], [m2, 0]));
      const A1 = padd(N, pscale(D, sc(conj(z1), -1))), A2 = padd(N, pscale(D, sc(conj(z2), -1)));
      // (zeta - z) A1 A2 + m1 D A2 + m2 D A1 = 0
      let P = pmul([zeta, [-1, 0]], pmul(A1, A2));
      P = padd(P, pscale(pmul(D, A2), [m1, 0]));
      P = padd(P, pscale(pmul(D, A1), [m2, 0]));
      return P;                                     // 6 coefficients: degree 5
    }
    /* Aberth-Ehrlich on flat arrays (re, im): allocation-free, warm-started, and stopped when the
       updates stall at the precision limit (roots clustered on an Earth-mass planet never get better) */
    const n5 = 5, ZR = new Float64Array(8), ZI = new Float64Array(8), CR = new Float64Array(8), CI = new Float64Array(8);
    function rootsFlat(P, deg, warm) {
      for (let i = 0; i <= deg; i++) { CR[i] = P[i][0]; CI[i] = P[i][1]; }
      if (!warm) for (let k = 0; k < deg; k++) { const a = 2 * Math.PI * k / deg + 0.4; ZR[k] = 1.6 * Math.cos(a); ZI[k] = 1.6 * Math.sin(a); }
      let prev = Infinity, stall = 0;
      for (let it = 0; it < 60; it++) {
        let maxw = 0;
        for (let i = 0; i < deg; i++) {
          const xr = ZR[i], xi = ZI[i];
          let pr = CR[deg], pi = CI[deg], dr = 0, di = 0, t;
          for (let k = deg - 1; k >= 0; k--) {
            t = dr * xr - di * xi + pr; di = dr * xi + di * xr + pi; dr = t;
            t = pr * xr - pi * xi + CR[k]; pi = pr * xi + pi * xr + CI[k]; pr = t;
          }
          if (pr === 0 && pi === 0) continue;
          let den = dr * dr + di * di; if (den === 0) continue;
          const rr = (pr * dr + pi * di) / den, ri = (pi * dr - pr * di) / den;     // p / p'
          let sr = 0, si = 0;
          for (let j = 0; j < deg; j++) if (j !== i) { const ar = xr - ZR[j], ai = xi - ZI[j], d2 = ar * ar + ai * ai; if (d2 > 0) { sr += ar / d2; si -= ai / d2; } }
          const br = 1 - (rr * sr - ri * si), bi = -(rr * si + ri * sr);
          den = br * br + bi * bi;
          const wr = (rr * br + ri * bi) / den, wi = (ri * br - rr * bi) / den;
          ZR[i] = xr - wr; ZI[i] = xi - wi;
          const w2 = wr * wr + wi * wi; if (w2 > maxw) maxw = w2;
        }
        if (maxw < 1e-28) break;
        if (maxw < 1e-18 && maxw > 0.25 * prev) { if (++stall > 2) break; } else stall = 0;
        prev = maxw;
      }
      const out = []; for (let k = 0; k < deg; k++) out.push([ZR[k], ZI[k]]);
      return out;
    }
    function roots(P, guess) {
      const deg = P.length - 1;
      if (guess && guess.length === deg) for (let k = 0; k < deg; k++) { ZR[k] = guess[k][0]; ZI[k] = guess[k][1]; }
      return rootsFlat(P, deg, !!(guess && guess.length === deg));
    }
    const lensEq = z => sub(sub(z, div([m1, 0], conj(sub(z, z1)))), div([m2, 0], conj(sub(z, z2))));
    const detJ = z => { const k = add(div([m1, 0], mul(conj(sub(z, z1)), conj(sub(z, z1)))), div([m2, 0], mul(conj(sub(z, z2)), conj(sub(z, z2))))); return 1 - abs2(k); };
    let last = null;
    /* Newton polish on the lens equation itself, which is far better conditioned for true images than the
       polynomial (whose spare roots crowd around a small planet). delta z = (kappa conj(f) - f) / (1 - |kappa|^2) */
    function polish(z0, zeta) {
      let x = z0[0], y = z0[1], best = Infinity, bx = x, by = y;
      for (let it = 0; it < 6; it++) {
        const ax = x, ay = y, bx2 = x - s, by2 = y;
        const d1 = ax * ax + ay * ay, d2 = bx2 * bx2 + by2 * by2;
        if (d1 === 0 || d2 === 0) break;
        // m/conj(w) = m w / |w|^2
        const fr = x - m1 * ax / d1 - m2 * bx2 / d2 - zeta[0], fi = y - m1 * ay / d1 - m2 * by2 / d2 - zeta[1];
        const r = Math.hypot(fr, fi);
        if (r < best) { best = r; bx = x; by = y; }
        if (r < 1e-15) break;
        // kappa = sum m / conj(w)^2 = m w^2 / |w|^4
        const kr = m1 * (ax * ax - ay * ay) / (d1 * d1) + m2 * (bx2 * bx2 - by2 * by2) / (d2 * d2);
        const ki = m1 * (2 * ax * ay) / (d1 * d1) + m2 * (2 * bx2 * by2) / (d2 * d2);
        const den = 1 - (kr * kr + ki * ki);
        if (Math.abs(den) < 1e-14) break;
        // kappa * conj(f) - f
        const nr = kr * fr + ki * fi - fr, ni = ki * fr - kr * fi - fi;
        x += nr / den; y += ni / den;
      }
      return [bx, by, best];
    }
    /* point-source magnification; returns {A, n, images: [[x, y, mag, parity]]} */
    function mag(zeta, keepImages) {
      const P = coeffs(zeta), z = roots(P, last);
      last = z;
      const tol = 1e-7 * (1 + Math.sqrt(abs2(zeta)));
      const imgs = [], found = []; let A = 0;
      for (const r of z) {
        const r0 = Math.hypot(...sub(lensEq(r), zeta));
        if (r0 > 1e-2) continue;                                   // a spare root of the polynomial, not an image
        const pz = r0 > 1e-13 ? polish(r, zeta) : [r[0], r[1], r0];
        if (pz[2] > tol) continue;
        if (found.some(f => Math.hypot(f[0] - pz[0], f[1] - pz[1]) < 1e-6)) continue;   // two roots polished onto one image
        found.push(pz);
        const dj = detJ([pz[0], pz[1]]); A += 1 / Math.abs(dj);
        if (keepImages) imgs.push([pz[0], pz[1], 1 / Math.abs(dj), Math.sign(dj)]);
      }
      return { A, n: found.length, images: imgs };
    }
    /* caustics: points of the critical curve, sum_k m_k / (z - z_k)^2 = exp(-i phi), mapped through the lens equation */
    function caustics(nphi) {
      const pts = [], crit = [];
      let g = null;
      for (let k = 0; k < nphi; k++) {
        const ph = 2 * Math.PI * k / nphi, e = [Math.cos(-ph), Math.sin(-ph)];
        // m1 (z - z2)^2 + m2 (z - z1)^2 - e (z - z1)^2 (z - z2)^2 = 0
        const a = pmul([sc(z2, -1), [1, 0]], [sc(z2, -1), [1, 0]]), b = pmul([sc(z1, -1), [1, 0]], [sc(z1, -1), [1, 0]]);
        const P = padd(padd(pscale(a, [m1, 0]), pscale(b, [m2, 0])), pscale(pmul(a, b), sc(e, -1)));
        g = roots(P, g);
        for (const r of g) { crit.push(r); pts.push(lensEq(r)); }
      }
      return { caustic: pts, critical: crit };
    }
    return { q, s, m1, m2, mag, lensEq, caustics, reset() { last = null; } };
  }

  /* single lens of mass m (Einstein radius sqrt(m)) */
  const paczynski = (u, m) => { const x = u / Math.sqrt(m || 1); return (x * x + 2) / (x * Math.sqrt(x * x + 4)); };

  /* Gauss-Legendre nodes and weights on [-1, 1] */
  function gauleg(n) {
    const x = new Float64Array(n), w = new Float64Array(n);
    for (let i = 0; i < (n + 1) >> 1; i++) {
      let z = Math.cos(Math.PI * (i + 0.75) / (n + 0.5)), pp = 0;
      for (let it = 0; it < 100; it++) {
        let p1 = 1, p2 = 0;
        for (let j = 0; j < n; j++) { const p3 = p2; p2 = p1; p1 = ((2 * j + 1) * z * p2 - j * p3) / (j + 1); }
        pp = n * (z * p1 - p2) / (z * z - 1);
        const dz = p1 / pp; z -= dz; if (Math.abs(dz) < 1e-15) break;
      }
      x[i] = -z; x[n - 1 - i] = z; w[i] = w[n - 1 - i] = 2 / ((1 - z * z) * pp * pp);
    }
    return { x, w };
  }
  const GL = gauleg(64);

  /* a uniform disk of radius r at distance u from a point lens of unit Einstein radius: exact magnification.
     In polar coordinates around the lens, the integral of A(R) R dR is R sqrt(R^2 + 4) / 2, which leaves one
     integral over angle; the substitution sin(phi) = (r/u) sin(theta) keeps it smooth for Gauss-Legendre. */
  function uniformDisk(u, r) {
    if (r <= 0) return paczynski(u);
    const F = x => 0.5 * x * Math.sqrt(x * x + 4);
    let sum = 0;
    if (u > r) {
      const k = r / u, h = Math.PI / 4;
      for (let i = 0; i < GL.x.length; i++) {
        const th = h * (GL.x[i] + 1), st = Math.sin(th), ct = Math.cos(th);
        const sp = k * st, cp = Math.sqrt(1 - sp * sp), up = u * cp, rc = r * ct;
        sum += GL.w[i] * h * (F(up + rc) - F(up - rc)) * (k * ct / cp);
      }
    } else {
      const h = Math.PI / 2;
      for (let i = 0; i < GL.x.length; i++) {
        const ph = h * (GL.x[i] + 1), sp = Math.sin(ph), cp = Math.cos(ph);
        sum += GL.w[i] * h * F(u * cp + Math.sqrt(Math.max(0, r * r - u * u * sp * sp)));
      }
    }
    return 2 * sum / (Math.PI * r * r);
  }
  /* the same with linear limb darkening I = 1 - g (1 - sqrt(1 - x^2)), as equal-area rings of uniform disks */
  function singleLens(u, rho, g, rings) {
    if (!rho || u > 30 * rho) return paczynski(u);
    const n = rings || 16; g = g == null ? 0.5 : g;
    const cum = x => x - g * (x + (2 / 3) * Math.pow(1 - x, 1.5) - 2 / 3);   // integral of I over x = (r/rho)^2
    let prev = 0, prevA = 0, num = 0, den = 0;
    for (let k = 1; k <= n; k++) {
      const x = k / n, r = rho * Math.sqrt(x), Ak = uniformDisk(u, r) * x;     // area-weighted
      const Ibar = (cum(x) - cum(prev)) / (x - prev);
      num += Ibar * (Ak - prevA); den += Ibar * (x - prev);
      prev = x; prevA = Ak;
    }
    return num / den;
  }

  /* finite-source magnification by inverse ray shooting, for a stretch of the star's track. Rays on a fine
     grid in the lens plane are mapped to the source plane; a ray adds the star's surface brightness wherever
     it lands on the disk. Only lens-plane cells that map near the track are shot: seeded from the images of
     points on the track and grown by flood fill. Lensing keeps surface brightness, so the magnification is
     the brightness the rays collect over the brightness of the disk. Samples at ua + k gs, k < m. */
  function* raysAlong(L, P, ua, m, gs, rho, g, o) {
    const c = rho / 4, k = (o && o.k) || 16, l = c / k, ub = ua + (m - 1) * gs, mar = 3 * c, s = L.s, m1 = L.m1, m2 = L.m2;
    const acc = new Float64Array(m), seen = new Set(), queue = [];
    const key = (ix, iy) => (ix + 32768) * 65536 + (iy + 32768);
    let work = 0;
    const push = (ix, iy) => { const kk = key(ix, iy); if (!seen.has(kk)) { seen.add(kk); queue.push(ix, iy); } };
    for (let u = ua - rho; u <= ub + rho + 1e-12; u += rho / 3) {
      for (const v of [-rho, -rho / 2, 0, rho / 2, rho]) {
        const z = P.at(u, v), r = L.mag(z, true);
        for (const im of r.images) push(Math.floor(im[0] / c), Math.floor(im[1] / c));
        if (++work % 200 === 0) yield work;
      }
    }
    const lo = ua - rho - mar, hi = ub + rho + mar, vmax = rho + mar, rho2 = rho * rho, inv = 1 / gs;
    let qi = 0;
    while (qi < queue.length) {
      const ix = queue[qi++], iy = queue[qi++];
      let x = (ix + 0.5) * c, y = (iy + 0.5) * c;
      let d1 = x * x + y * y, bx = x - s, d2 = bx * bx + y * y;
      let zx = x - m1 * x / d1 - m2 * bx / d2, zy = y - m1 * y / d1 - m2 * y / d2;
      let [u, v] = P.toPath(zx, zy);
      if (v < -vmax || v > vmax || u < lo || u > hi) continue;
      push(ix + 1, iy); push(ix - 1, iy); push(ix, iy + 1); push(ix, iy - 1);
      // shoot the cell
      for (let a = 0; a < k; a++) {
        x = (ix + (a + 0.5) / k) * c;
        for (let b = 0; b < k; b++) {
          y = (iy + (b + 0.5) / k) * c;
          d1 = x * x + y * y; bx = x - s; d2 = bx * bx + y * y;
          zx = x - m1 * x / d1 - m2 * bx / d2; zy = y - m1 * y / d1 - m2 * y / d2;
          const dx = zx - P.cx, dy = zy - P.cy;
          v = -dx * P.sa + dy * P.ca;
          if (v <= -rho || v >= rho) continue;
          u = dx * P.ca + dy * P.sa;
          const w = Math.sqrt(rho2 - v * v);
          let k0 = Math.ceil((u - w - ua) * inv), k1 = Math.floor((u + w - ua) * inv);
          if (k0 < 0) k0 = 0; if (k1 > m - 1) k1 = m - 1;
          for (let kk = k0; kk <= k1; kk++) {
            const du = u - ua - kk * gs, r2 = (du * du + v * v) / rho2;
            if (r2 < 1) acc[kk] += 1 - g * (1 - Math.sqrt(1 - r2));
          }
        }
      }
      if (++work % 40 === 0) yield work;
    }
    const norm = l * l / (Math.PI * rho2 * (1 - g / 3));
    for (let i = 0; i < m; i++) acc[i] *= norm;
    return acc;
  }

  /* light curve along a straight path. The star moves along zeta(u) = c + u e, with e = (cos a, sin a) and
     c the point of the path closest to the host; u is in Einstein radii, so time = u * tE.
     1. point-source magnification every du;
     2. where the planet changes that by more than thr, three rows of point-source samples every rho/4
        (on the path and rho to either side) give the curvature of the magnification across the star;
     3. where the curvature is large (caustics nearby), the finite star is done by ray shooting; elsewhere a
        quadrupole correction is enough (Gould 2008).
     A generator, so a page can run it a slice at a time; lightCurve() runs it to the end. */
  function* lightCurveGen(L, o) {
    const U = o.U || 1.6, rho = o.rho, ca = Math.cos(o.angle), sa = Math.sin(o.angle), cx = o.cx, cy = o.cy;
    const g = o.limb == null ? 0.5 : o.limb, du = o.du || 0.002, thr = o.thr || 5e-4;
    const at = (u, v) => [cx + u * ca - v * sa, cy + u * sa + v * ca];
    const P = { at, ca, sa, cx, cy, toPath: (x, y) => { const dx = x - cx, dy = y - cy; return [dx * ca + dy * sa, -dx * sa + dy * ca]; } };
    const sm = Math.sqrt(L.m1);
    const ref = u => { const z = at(u, 0); return singleLens(Math.hypot(z[0], z[1]) / sm, rho / sm, g); };
    let work = 0;
    // 1. coarse
    const cu = [], cA = [];
    L.reset();
    for (let i = 0, n = Math.round(2 * U / du); i <= n; i++) {
      const u = -U + i * du; cu.push(u); cA.push(L.mag(at(u, 0)).A);
      if (++work % 150 === 0) yield work;
    }
    // windows of planet influence
    const win = [], pad = du + 6 * rho;
    for (let i = 0; i < cu.length; i++) {
      if (Math.abs(cA[i] / ref(cu[i]) - 1) <= thr) continue;
      const a = cu[i] - pad, b = cu[i] + pad, w = win[win.length - 1];
      if (w && a <= w[1]) w[1] = Math.max(w[1], b); else win.push([a, b]);
    }
    const out = [];
    for (let i = 0; i < cu.length; i++) if (!win.some(w => cu[i] >= w[0] && cu[i] <= w[1])) out.push([cu[i], cA[i]]);
    const zones = [];
    for (const [a, b] of win) {
      // 2. three rows every rho/4
      const h = rho / 4, n = Math.ceil((b - a) / h) + 1, C = new Float64Array(n), Pp = new Float64Array(n), M = new Float64Array(n), NI = new Int8Array(n);
      for (const [row, v] of [[C, 0], [Pp, rho], [M, -rho]]) {
        L.reset();
        for (let i = 0; i < n; i++) {
          const r = L.mag(at(a + i * h, v)); row[i] = r.A; if (v === 0) NI[i] = r.n;
          if (++work % 150 === 0) yield work;
        }
      }
      // 3. flag samples whose disk needs rays: big curvature, or the image count changes nearby
      const flag = new Uint8Array(n);
      for (let i = 0; i < n; i++) {
        const l = C[Math.max(0, i - 4)], r = C[Math.min(n - 1, i + 4)];
        const Q = (l + r + Pp[i] + M[i]) / 4 - C[i];
        if (Math.abs(Q) > 1e-3 * C[i] || (i > 0 && NI[i] !== NI[i - 1])) for (let k = Math.max(0, i - 12); k <= Math.min(n - 1, i + 12); k++) flag[k] = 1;
      }
      let i = 0;
      while (i < n) {
        if (!flag[i]) {
          const l = C[Math.max(0, i - 4)], r = C[Math.min(n - 1, i + 4)];
          out.push([a + i * h, C[i] + ((l + r + Pp[i] + M[i]) / 4 - C[i]) / 2]);
          i++; continue;
        }
        let j = i; while (j + 1 < n && flag[j + 1]) j++;
        const gs = rho / (o.res || 6), ua = a + i * h, m = Math.max(1, Math.round((j - i) * h / gs)) + 1;
        const it = raysAlong(L, P, ua, m, gs, rho, g, o);
        let r; while (!(r = it.next()).done) if (++work % 4 === 0) yield work;
        for (let k = 0; k < m; k++) out.push([ua + k * gs, r.value[k]]);
        zones.push([ua, ua + (m - 1) * gs]);
        i = j + 1;
      }
    }
    out.sort((p, q) => p[0] - q[0]);
    const pts = out.map(p => [p[0], p[1], ref(p[0])]);
    return { pts, windows: win, zones, work };
  }
  function lightCurve(L, o) { const it = lightCurveGen(L, o); let r; do r = it.next(); while (!r.done); return r.value; }

  /* source-plane position for every pixel of a lens-plane view (for drawing the images: lensing keeps
     surface brightness, so a pixel shows the star's brightness at the point it maps to) */
  function lensMap(masses, x0, y0, half, W, H) {
    const out = new Float32Array(2 * W * H), sc = 2 * half / W;
    for (let j = 0; j < H; j++) {
      const y = y0 + (H / 2 - j - 0.5) * sc;
      for (let i = 0; i < W; i++) {
        const x = x0 + (i + 0.5 - W / 2) * sc;
        let zx = x, zy = y;
        for (const mk of masses) { const dx = x - mk.x, dy = y - mk.y, d2 = dx * dx + dy * dy || 1e-30; zx -= mk.m * dx / d2; zy -= mk.m * dy / d2; }
        const p = 2 * (j * W + i); out[p] = zx; out[p + 1] = zy;
      }
    }
    return out;
  }

  /* caustic curves as polylines: critical-curve roots tracked in angle, mapped to the source plane */
  function causticLines(L, n, jump) {
    const c = L.caustics(n), lines = [];
    for (let k = 0; k < 4; k++) {
      let cur = [];
      for (let i = 0; i <= n; i++) {
        const p = c.caustic[4 * (i % n) + k];
        const prev = cur[cur.length - 1];
        if (prev && Math.hypot(p[0] - prev[0], p[1] - prev[1]) > jump) { if (cur.length > 1) lines.push(cur); cur = []; }
        cur.push(p);
      }
      if (cur.length > 1) lines.push(cur);
    }
    return lines;
  }

  /* how much the planet changes the brightness of a point-like star, on a grid around (x0, y0) */
  function* footprintGen(L, x0, y0, half, N, buf) {
    const out = buf || new Float32Array(N * N), sm = Math.sqrt(L.m1), sc = 2 * half / N;
    for (let j = 0; j < N; j++) {
      L.reset();
      const y = y0 + (N / 2 - j - 0.5) * sc;
      for (let ii = 0; ii < N; ii++) {
        const i = j & 1 ? N - 1 - ii : ii, x = x0 + (i + 0.5 - N / 2) * sc;
        out[j * N + i] = L.mag([x, y]).A / paczynski(Math.hypot(x, y) / sm) - 1;
      }
      yield j;
    }
    return out;
  }

  root.MicroLens = { Lens, paczynski, uniformDisk, singleLens, lightCurveGen, lightCurve, lensMap, causticLines, footprintGen };
  if (typeof module !== 'undefined') module.exports = root.MicroLens;
})(typeof window !== 'undefined' ? window : globalThis);
