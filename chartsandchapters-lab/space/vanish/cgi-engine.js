/* Make the star vanish: optics engine.
   Single-wavelength Fourier optics for a Lyot coronagraph on a Roman-like aperture with two
   deformable mirrors (DM1 in the pupil, DM2 a short Fresnel distance away). All arrays are kept
   in FFT order (origin at index 0), so the shifted transforms of the Python model reduce to plain
   FFTs. The mirror shapes for each round of dark-hole digging come precomputed (EFC, Python);
   every image is recomputed here from them. Python reference: chartsandchapters-lab/space/vanish/model/ */
(function (root) {
  'use strict';

  function makeFFT2(n) {
    var levels = Math.round(Math.log2(n)), rev = new Uint32Array(n), i, b;
    for (i = 0; i < n; i++) { var r = 0, x = i; for (b = 0; b < levels; b++) { r = (r << 1) | (x & 1); x >>= 1; } rev[i] = r; }
    var cs = new Float64Array(n / 2), sn = new Float64Array(n / 2);
    for (i = 0; i < n / 2; i++) { cs[i] = Math.cos(2 * Math.PI * i / n); sn[i] = Math.sin(2 * Math.PI * i / n); }
    var tr = new Float64Array(n), ti = new Float64Array(n);
    function line(re, im, off, stride, inv) {
      var j, k, size, half, step, s, a, bb, wr, wi, xr, xi;
      for (j = 0; j < n; j++) { tr[rev[j]] = re[off + j * stride]; ti[rev[j]] = im[off + j * stride]; }
      for (size = 2; size <= n; size <<= 1) {
        half = size >> 1; step = n / size;
        for (s = 0; s < n; s += size) {
          for (j = 0; j < half; j++) {
            k = j * step; wr = cs[k]; wi = inv ? sn[k] : -sn[k];
            a = s + j; bb = a + half;
            xr = tr[bb] * wr - ti[bb] * wi; xi = tr[bb] * wi + ti[bb] * wr;
            tr[bb] = tr[a] - xr; ti[bb] = ti[a] - xi; tr[a] += xr; ti[a] += xi;
          }
        }
      }
      for (j = 0; j < n; j++) { re[off + j * stride] = tr[j]; im[off + j * stride] = ti[j]; }
    }
    return function fft2(re, im, inv) {
      var r;
      for (r = 0; r < n; r++) line(re, im, r * n, 1, inv);
      for (r = 0; r < n; r++) line(re, im, r, n, inv);
      if (inv) { var sc = 1 / (n * n); for (r = 0; r < n * n; r++) { re[r] *= sc; im[r] *= sc; } }
    };
  }

  function f32(b64) {
    var bin = root.atob ? root.atob(b64) : Buffer.from(b64, 'base64').toString('binary');
    var u8 = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    return new Float32Array(u8.buffer);
  }

  function CGI(d, opt) {
    opt = opt || {};
    var N = d.N, NN = N * N, DPX = d.DPX, NA = d.NA, S = d.S, half = (S - 1) / 2, nact = d.nact;
    var fft2 = makeFFT2(N);
    var pos = function (i) { return i < N / 2 ? i : i - N; };
    var idx = function (py, px) { return ((py + N) % N) * N + ((px + N) % N); };

    // pupil-plane maps from the centred crop (positions -half..half)
    function place(b64) {
      var src = f32(b64), out = new Float64Array(NN);
      for (var r = 0; r < S; r++) for (var c = 0; c < S; c++) out[idx(r - half, c - half)] = src[r * S + c];
      return out;
    }
    var P = place(d.P), L = place(d.L), PH = place(d.ph), AM = place(d.am), DRIFT = place(d.drift);
    var sumP = 0, sumLP = 0, k, i, j;
    for (k = 0; k < NN; k++) { sumP += P[k]; sumLP += L[k] * P[k]; }
    var I0lyot = sumLP * sumLP, I0raw = sumP * sumP;

    // focal-plane masks (4 px per lambda/D) and the Fresnel transfer function between the DMs
    var OCC = new Float64Array(NN), DH = new Uint8Array(NN), nDH = 0, Hr = new Float64Array(NN), Hi = new Float64Array(NN);
    var spl = N / DPX;
    for (i = 0; i < N; i++) for (j = 0; j < N; j++) {
      k = i * N + j;
      var rr = Math.hypot(pos(i), pos(j)) / spl;
      OCC[k] = rr > d.occ ? 1 : 0;
      if (rr >= d.dh[0] && rr <= d.dh[1]) { DH[k] = 1; nDH++; }
      var fx = pos(j) / N * DPX, fy = pos(i) / N * DPX, a = -Math.PI * d.Q * (fx * fx + fy * fy);
      Hr[k] = Math.cos(a); Hi[k] = Math.sin(a);
    }

    // separable Gaussian influence functions, FFT order
    var G = new Float64Array(NA * N), ac;
    for (k = 0; k < NA; k++) {
      ac = (k - (NA - 1) / 2) * d.pitch;
      for (i = 0; i < N; i++) { var t = (pos(i) - ac) / d.sig; G[k * N + i] = Math.exp(-0.5 * t * t); }
    }
    var actIdx = [];
    for (k = 0; k < NA * NA; k++) if (d.act.charCodeAt(k) === 49) actIdx.push(k);
    var CMDS = f32(d.cmds);
    var A = new Float64Array(NA * NA), T = new Float64Array(NA * N);
    function dmPhase(cmd, off, out) {
      A.fill(0);
      for (var q = 0; q < nact; q++) A[actIdx[q]] = cmd[off + q];
      // T = A * G  (NA x N), out[y][x] = sum_iy G[iy][y] T[iy][x]
      var iy, ix, x, y, s;
      for (iy = 0; iy < NA; iy++) for (x = 0; x < N; x++) {
        s = 0; for (ix = 0; ix < NA; ix++) s += A[iy * NA + ix] * G[ix * N + x];
        T[iy * N + x] = s;
      }
      for (y = 0; y < N; y++) for (x = 0; x < N; x++) {
        s = 0; for (iy = 0; iy < NA; iy++) s += G[iy * N + y] * T[iy * N + x];
        out[y * N + x] = s;
      }
      return out;
    }
    var DM1 = new Float64Array(NN), DM2 = new Float64Array(NN), round = -1;
    function setRound(r) {
      r = Math.max(0, Math.min(d.rounds - 1, r | 0));
      if (r === round) return;
      dmPhase(CMDS, r * 2 * nact, DM1); dmPhase(CMDS, r * 2 * nact + nact, DM2); round = r;
    }
    setRound(0);

    var Er = new Float64Array(NN), Ei = new Float64Array(NN);
    var Lr = new Float64Array(NN), Li = new Float64Array(NN);   // Lyot-plane (or pupil) field kept for the display transform

    /* one pass through the instrument. o: {occ, lyot, dms, drift (pm), tilt [u, v] lambda/D}
       returns the dark-hole mean (relative to the star's peak through the same stop), and leaves the
       field just before the camera in Lr/Li */
    function pass(o) {
      var tu = o.tilt ? o.tilt[0] : 0, tv = o.tilt ? o.tilt[1] : 0, drift = o.drift || 0;
      var dms = o.dms !== false, q, ph, amp, c, s, re, im;
      for (i = 0; i < N; i++) for (j = 0; j < N; j++) {
        q = i * N + j;
        if (P[q] === 0) { Er[q] = 0; Ei[q] = 0; continue; }
        amp = P[q] * (1 + AM[q]);
        ph = PH[q] + 2 * Math.PI * (tu * pos(j) + tv * pos(i)) / DPX + drift * DRIFT[q] + (dms ? DM1[q] : 0);
        Er[q] = amp * Math.cos(ph); Ei[q] = amp * Math.sin(ph);
      }
      if (o.occ === false && o.lyot === false && !dms) {
        // plain telescope: the camera sees the pupil field transformed directly
        Lr.set(Er); Li.set(Ei);
      } else {
        fft2(Er, Ei, false);
        if (dms) {
          for (q = 0; q < NN; q++) { re = Er[q] * Hr[q] - Ei[q] * Hi[q]; im = Er[q] * Hi[q] + Ei[q] * Hr[q]; Er[q] = re; Ei[q] = im; }
          fft2(Er, Ei, true);
          for (q = 0; q < NN; q++) { if (Er[q] === 0 && Ei[q] === 0) continue; c = Math.cos(DM2[q]); s = Math.sin(DM2[q]); re = Er[q] * c - Ei[q] * s; im = Er[q] * s + Ei[q] * c; Er[q] = re; Ei[q] = im; }
          fft2(Er, Ei, false);
          for (q = 0; q < NN; q++) { re = Er[q] * Hr[q] + Ei[q] * Hi[q]; im = Ei[q] * Hr[q] - Er[q] * Hi[q]; Er[q] = re; Ei[q] = im; }
        }
        if (o.occ !== false) for (q = 0; q < NN; q++) { Er[q] *= OCC[q]; Ei[q] *= OCC[q]; }
        fft2(Er, Ei, true);
        if (o.lyot !== false) for (q = 0; q < NN; q++) { Er[q] *= L[q]; Ei[q] *= L[q]; }
        Lr.set(Er); Li.set(Ei);
      }
      fft2(Er, Ei, false);
      var norm = o.lyot !== false ? I0lyot : I0raw, sum = 0;
      for (q = 0; q < NN; q++) if (DH[q]) sum += Er[q] * Er[q] + Ei[q] * Ei[q];
      return { dh: sum / nDH / norm, norm: norm, peak: (Er[0] * Er[0] + Ei[0] * Ei[0]) / norm };
    }

    // display transform: matrix Fourier transform of the kept field onto an M x M grid (du lambda/D).
    // The kept field always lies inside the beam (radius < 18 px): without a Lyot stop the camera just
    // re-images the first focal plane, so the mask-only view is the unmasked view with the dot cut out.
    var M = opt.M || 200, du = opt.du || 0.125, kern = {};
    function kernel(h) {
      if (kern[h]) return kern[h];
      var W = 2 * h + 1, wr = new Float64Array(M * W), wi = new Float64Array(M * W);
      for (var m = 0; m < M; m++) for (var x = 0; x < W; x++) {
        var ang = -2 * Math.PI * ((m - (M - 1) / 2) * du) * (x - h) / DPX;
        wr[m * W + x] = Math.cos(ang); wi[m * W + x] = Math.sin(ang);
      }
      return (kern[h] = { h: h, W: W, wr: wr, wi: wi, cr: new Float64Array(W * W), ci: new Float64Array(W * W), tr: new Float64Array(W * M), ti: new Float64Array(W * M) });
    }
    function display(h, norm, out, scale, add) {
      var K = kernel(h), W = K.W, Wr = K.wr, Wi = K.wi, Cr = K.cr, Ci = K.ci, Tr = K.tr, Ti = K.ti;
      var y, x2, mm, nn, sr, si, a, b, ix2;
      for (y = 0; y < W; y++) for (x2 = 0; x2 < W; x2++) { ix2 = idx(y - h, x2 - h); Cr[y * W + x2] = Lr[ix2]; Ci[y * W + x2] = Li[ix2]; }
      for (y = 0; y < W; y++) for (mm = 0; mm < M; mm++) {
        sr = 0; si = 0;
        for (x2 = 0; x2 < W; x2++) { a = Cr[y * W + x2]; b = Ci[y * W + x2]; sr += a * Wr[mm * W + x2] - b * Wi[mm * W + x2]; si += a * Wi[mm * W + x2] + b * Wr[mm * W + x2]; }
        Tr[y * M + mm] = sr; Ti[y * M + mm] = si;
      }
      var inv = scale / norm;
      for (nn = 0; nn < M; nn++) for (mm = 0; mm < M; mm++) {
        sr = 0; si = 0;
        for (y = 0; y < W; y++) { a = Tr[y * M + mm]; b = Ti[y * M + mm]; sr += a * Wr[nn * W + y] - b * Wi[nn * W + y]; si += a * Wi[nn * W + y] + b * Wr[nn * W + y]; }
        out[nn * M + mm] = (add ? out[nn * M + mm] : 0) + (sr * sr + si * si) * inv;
      }
    }

    /* full image: star, plus a planet of contrast c at [u, v] lambda/D, kept separately so the page can
       judge honestly whether the planet stands out from the speckles around it */
    var star = new Float32Array(M * M), planet = new Float32Array(M * M), img = new Float32Array(M * M);
    function render(o) {
      var maskOnly = o.occ !== false && o.lyot === false, q, uu, vv;
      var oo = maskOnly ? { occ: false, lyot: false, dms: o.dms, drift: o.drift } : o;
      var st = pass(oo);
      display(half, st.norm, star, 1, false);
      planet.fill(0);
      if (o.planet && o.planet.c > 0) {
        var pl = pass({ occ: oo.occ, lyot: oo.lyot, dms: oo.dms, drift: oo.drift, tilt: [o.planet.u, o.planet.v] });
        display(half, pl.norm, planet, o.planet.c, false);
      }
      if (maskOnly) for (var yy = 0; yy < M; yy++) for (var xx = 0; xx < M; xx++) {
        uu = (xx - (M - 1) / 2) * du; vv = (yy - (M - 1) / 2) * du;
        if (Math.hypot(uu, vv) <= d.occ) { star[yy * M + xx] = 0; planet[yy * M + xx] = 0; }
      }
      for (q = 0; q < M * M; q++) img[q] = star[q] + planet[q];
      return { dh: st.dh, img: img, star: star, planet: planet };
    }

    return {
      N: N, M: M, du: du, occ: d.occ, dh: d.dh, rounds: d.rounds, hist: d.hist, P: P, L: L, DM1: DM1, DM2: DM2, pos: pos,
      setRound: setRound, pass: pass, render: render, I0lyot: I0lyot, I0raw: I0raw,
      dmPhase: function (r, which, out) { return dmPhase(CMDS, r * 2 * nact + (which === 2 ? nact : 0), out || new Float64Array(NN)); }
    };
  }

  root.CGI = CGI;
  if (typeof module !== 'undefined') module.exports = CGI;
})(typeof window !== 'undefined' ? window : globalThis);
