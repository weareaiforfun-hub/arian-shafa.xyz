# independent check: brute-force inverse ray shooting over whole lens-plane boxes (numpy), limb-darkened disk
import json, sys, numpy as np
d = json.load(open('lc_s1.3_d0.json'))
rho, ang, s = d['rho'], d['ang'], d['s']
ca, sa = np.cos(ang), np.sin(ang)
g = 0.5
for name in sys.argv[1:]:
    P = d['planets'][name]; q = P['q']; cx, cy = P['cx'], P['cy']
    m1, m2 = 1/(1+q), q/(1+q)
    pts = np.array(P['pts'])
    # compare over the stretch u in [ua, ub] around the blip
    xc = s - 1/s; ub0 = xc*ca
    half = {'earth': 0.012, 'neptune': 0.03}[name]
    sel = (pts[:,0] > ub0-half) & (pts[:,0] < ub0+half)
    us = pts[sel,0][::3]; Ajs = pts[sel,1][::3]
    # lens-plane boxes: around the planet (major image) and around the minor image
    zmin = (xc - np.sqrt(xc*xc+4))/2
    boxes = [(s, 0.0, 0.06 if name=='earth' else 0.12), (zmin, 0.0, 0.03 if name=='earth' else 0.06)]
    l = 1.0e-5 if name == 'earth' else 1.6e-5
    acc = np.zeros(len(us))
    for (bx, by, bh) in boxes:
        n = int(2*bh/l)
        xs = bx - bh + (np.arange(n)+0.5)*l
        for j0 in range(0, n, 400):
            ys = by - bh + (np.arange(j0, min(n, j0+400))+0.5)*l
            X, Y = np.meshgrid(xs, ys)
            d1 = X*X+Y*Y; dx2 = X-s; d2 = dx2*dx2+Y*Y
            zx = X - m1*X/d1 - m2*dx2/d2; zy = Y - m1*Y/d1 - m2*Y/d2
            ddx = zx-cx; ddy = zy-cy
            v = -ddx*sa + ddy*ca; u = ddx*ca + ddy*sa
            keep = (np.abs(v) < rho) & (u > us[0]-rho) & (u < us[-1]+rho)
            u = u[keep]; v = v[keep]
            for i, uk in enumerate(us):
                r2 = ((u-uk)**2 + v*v)/rho**2
                m = r2 < 1
                acc[i] += np.sum(1 - g*(1-np.sqrt(1-r2[m])))
        # check the box edges are dark (no rays near the strip at the border)
    A = acc * l*l / (np.pi*rho*rho*(1-g/3))
    rel = A/Ajs - 1
    print(name, 'samples', len(us), 'max |rel diff| %.3f%%' % (100*np.max(np.abs(rel))), 'mean %.3f%%' % (100*np.mean(rel)), 'peak JS %.4f IRS %.4f' % (Ajs.max(), A[np.argmax(Ajs)]))
    worst = np.argsort(-np.abs(rel))[:4]
    for w in worst: print('   day %.3f  JS %.4f  IRS %.4f  %.3f%%' % (us[w]*30, Ajs[w], A[w], 100*rel[w]))
