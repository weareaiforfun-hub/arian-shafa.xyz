"""Dig the dark hole: electric field conjugation (Gauss-Newton with Tikhonov regularisation), re-linearised
every round, with beta bumping. Writes efc_<tag>.npz. Usage: python3 efc.py final iters=18"""
import sys, time, json, pathlib, numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cgi_model import Model
tag = sys.argv[1]; kw = {}
for a in sys.argv[2:]:
    k, v = a.split('='); kw[k] = float(v) if '.' in v or 'e' in v else int(v)
iters = int(kw.pop('iters', 18)); b0 = float(kw.pop('b0', -3.0))
m = Model(**kw); n = m.NACT
a = np.zeros(2 * n); hist = []; cmds = [a.copy()]
c, _ = m.contrast(a[:n], a[n:]); hist.append(c)
b = b0; t = time.time()
for it in range(iters):
    G = m.jacobian(a[:n], a[n:]); GtG = G.T @ G; smax = np.linalg.eigvalsh(GtG).max()
    e = m.forward(a[:n], a[n:])[m.DHm]; y = np.concatenate([e.real, e.imag])
    for tries in range(4):
        da = -np.linalg.solve(GtG + (10.0 ** b) * smax * np.eye(2 * n), G.T @ y)
        cn, _ = m.contrast(a[:n] + da[:n], a[n:] + da[n:])
        if cn < c: break
        b += 1.0                     # too aggressive: more regularisation
    a = a + da; c = cn; hist.append(c); cmds.append(a.copy())
    print(f'{tag} it {it+1:2d} beta {b:4.1f} contrast {c:.3e}  ({time.time()-t:.0f}s)', flush=True)
    b = max(b - 0.5, -6.0)           # gently relax towards deeper correction
s1 = m.dm_phase(a[:n]) * 575 / (4 * np.pi); s2 = m.dm_phase(a[n:]) * 575 / (4 * np.pi)
print(f'{tag} final {c:.3e}  DM1 rms {s1[m.inside].std():.2f} nm  DM2 rms {s2[m.inside].std():.2f} nm')
np.savez(HERE / f'efc_{tag}.npz', cmds=np.array(cmds), hist=np.array(hist), kw=json.dumps(kw))
