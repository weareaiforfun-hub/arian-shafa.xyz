"""Check the EFC rounds, calibrate the drift pattern, and write ../cgi-data.json for the page."""
import sys, json, base64, pathlib, numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cgi_model import Model
m = Model(); n = m.NACT; N = m.N; c0 = N // 2
d = np.load(HERE / 'efc_final.npz'); cmds = d['cmds']; hist = d['hist']
# 1. verify per-round contrast
chk = [m.contrast(a[:n], a[n:])[0] for a in cmds[[0, 6, 12, 18]]]
print('hist', ' '.join(f'{h:.2e}' for h in hist[[0, 6, 12, 18]]), '| recomputed', ' '.join(f'{c:.2e}' for c in chk))
# 2. drift pattern: low-order Zernike mix (thermal drift), unit RMS wavefront (1 pm) -> radians
c = np.arange(N) - c0; X, Y = np.meshgrid(c, c); R = m.DPX / 2
rho = np.hypot(X, Y) / R; th = np.arctan2(Y, X); w = m.inside
Z = [rho**2*np.cos(2*th), rho**2*np.sin(2*th), (3*rho**3-2*rho)*np.cos(th), (3*rho**3-2*rho)*np.sin(th),
     rho**3*np.cos(3*th), rho**3*np.sin(3*th), 6*rho**4-6*rho**2+1, (4*rho**4-3*rho**2)*np.cos(2*th), (4*rho**4-3*rho**2)*np.sin(2*th)]
rng = np.random.default_rng(11); coef = rng.normal(size=len(Z)) / np.arange(1, len(Z) + 1) ** 0.5
D = sum(k * z for k, z in zip(coef, Z)); D = D - D[w].mean(); D = D / D[w].std() * w
pm2rad = 2 * np.pi * 1e-3 / 575.0
a = cmds[-1]
def dh_and_planet(pm, sep=(6.0, 0.0)):
    E = m.field_in(extra_phase=D * pm * pm2rad)
    I = np.abs(m.forward(a[:n], a[n:], E=E)) ** 2
    Ep = m.field_in(tilt=sep, extra_phase=D * pm * pm2rad)
    Ip = np.abs(m.forward(a[:n], a[n:], E=Ep)) ** 2
    return I[m.DHm].mean(), I, Ip
print('pm   mean DH   ring mean@6 (5.5-6.5)  ')
for pm in [0, 1, 3, 10, 30, 100, 300, 1000]:
    mean, I, Ip = dh_and_planet(pm)
    ring = (m.rf >= 5.5) & (m.rf <= 6.5)
    print(f'{pm:5d}  {mean:.2e}  {I[ring].mean():.2e}  planet-peak(unit contrast)={Ip.max():.3f}')
# 3. planet throughput vs separation, no drift
for s in [2, 3, 4, 6, 9, 11]:
    Ip = np.abs(m.forward(a[:n], a[n:], E=m.field_in(tilt=(s, 0)))) ** 2
    print(f'sep {s}: planet peak {Ip.max():.3f}')
# 4. export (centred crop, positions -18..18 around pixel 64)
S = 37; k0 = c0 - 18
crop = lambda A: A[k0:k0 + S, k0:k0 + S]
b64 = lambda A: base64.b64encode(np.ascontiguousarray(A, dtype='<f4').tobytes()).decode()
out = dict(N=N, DPX=m.DPX, NA=m.NA, Q=m.Q, occ=2.6, dh=[3, 9], lam=575, sig=m.sig, pitch=m.DPX / m.NA,
           k0=int(k0), S=S, I0=float(m.I0), nact=n,
           act=''.join('1' if v else '0' for v in m.act.ravel()),
           P=b64(crop(m.P)), L=b64(crop(m.L)), ph=b64(crop(m.ph)), am=b64(crop(m.am)), drift=b64(crop(D * pm2rad)),
           cmds=b64(cmds), rounds=int(len(cmds)), hist=[float(h) for h in hist])
dst = HERE.parent / 'cgi-data.json'
json.dump(out, open(dst, 'w'), separators=(',', ':'))
print('json bytes', dst.stat().st_size)
