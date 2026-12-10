"""Independent reference: numpy.roots on the same polynomial + inverse ray shooting check."""
import numpy as np, json, sys
def mag(zeta, q, s):
    m1, m2 = 1/(1+q), q/(1+q); z1, z2 = 0.0, s
    zb = np.conj(zeta)
    D = np.polymul([1, -z1], [1, -z2])                       # highest power first (numpy)
    N = np.polyadd(np.polyadd(zb * D, m1 * np.array([1, -z2])), m2 * np.array([1, -z1]))
    A1 = np.polyadd(N, -np.conj(z1) * D); A2 = np.polyadd(N, -np.conj(z2) * D)
    P = np.polyadd(np.polyadd(np.polymul([-1, zeta], np.polymul(A1, A2)), m1 * np.polymul(D, A2)), m2 * np.polymul(D, A1))
    A = 0; n = 0
    for z in np.roots(P):
        e = z - m1/np.conj(z - z1) - m2/np.conj(z - z2) - zeta
        if abs(e) < 1e-6 * (1 + abs(zeta)):
            k = m1/np.conj(z - z1)**2 + m2/np.conj(z - z2)**2
            A += 1/abs(1 - abs(k)**2); n += 1
    return A, n
rng = np.random.default_rng(3)
cases = []
for q, s in [(1.9e-3, 1.15), (1.0e-4, 1.15), (6e-6, 1.15), (6e-6, 0.85), (0.3, 1.0)]:
    xc = s - 1/s
    for k in range(12):
        if k < 6: zeta = complex(rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2))
        else: zeta = complex(xc + rng.normal(0, 3*np.sqrt(q)), rng.normal(0, 3*np.sqrt(q)))
        A, n = mag(zeta, q, s)
        cases.append(dict(q=q, s=s, x=zeta.real, y=zeta.imag, A=A, n=n))
json.dump(cases, open('ref.json', 'w'))
# ray-shooting cross-check of one finite source near the Jupiter planetary caustic
q, s = 1.9e-3, 1.15; m1, m2 = 1/(1+q), q/(1+q)
zc = complex(s - 1/s + 0.01, 0.004); rho = 0.01
n = 4000; L = 2.2
x = np.linspace(-L, L, n); X, Y = np.meshgrid(x, x); Z = X + 1j*Y
Zeta = Z - m1/np.conj(Z) - m2/np.conj(Z - s)
inside = np.abs(Zeta - zc) < rho
cell = (x[1]-x[0])**2
A_rs = inside.sum() * cell / (np.pi * rho**2)
# brute-force polynomial average over the disk
pts = []; g = (np.sqrt(5)-1)/2*2*np.pi
for i in range(4000):
    r = rho*np.sqrt((i+0.5)/4000); t = i*g; pts.append(zc + r*np.exp(1j*t))
A_poly = np.mean([mag(p, q, s)[0] for p in pts])
print(f'finite source rho={rho}: ray shooting {A_rs:.4f}  polynomial disk average {A_poly:.4f}')
