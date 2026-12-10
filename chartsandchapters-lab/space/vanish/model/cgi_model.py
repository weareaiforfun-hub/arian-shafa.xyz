"""Coronagraph model for 'Make the star vanish' (single wavelength, 575 nm).
Roman-like aperture (2.4 m class, ~30% central obscuration, six struts), aberrations,
two DMs (DM1 in the pupil, DM2 a short Fresnel distance away), Lyot coronagraph
(hard occulting spot + Lyot stop), contrast normalised to the off-axis peak."""
import numpy as np

LAM_NM = 575.0

def coords(n, ss=1):
    # integer-centred: pixel n/2 is the origin (the FFT origin after fftshift), so the pupil,
    # the masks and the star all share one centre. Sub-samples sit inside each pixel.
    c = (np.arange(n * ss) + 0.5) / ss - 0.5 - n / 2
    return np.meshgrid(c, c)

def struts(x, y, R, half_w, s_sign_offsets=True):
    """Six bars, in three pairs, each offset sideways so pairs meet the obscuration like a tripod."""
    m = np.zeros_like(x, dtype=bool)
    for base in (90, 210, 330):
        for s in (-1, 1):
            ang = np.deg2rad(base + s * 14)
            ux, uy = np.cos(ang), np.sin(ang); nx, ny = -uy, ux
            along = x * ux + y * uy; across = x * nx + y * ny - s * 0.18 * R
            m |= (np.abs(across) <= half_w) & (along > 0)
    return m

class Model:
    def __init__(self, N=128, DPX=32, NA=24, Q=0.01, phase_rad=0.04, amp=0.004, seed=7,
                 occ=2.6, dh=(3, 9), lyot=(0.86, 0.40), strut_w=0.026, lyot_strut_w=0.06, ss=8):
        self.N, self.DPX, self.NA, self.Q = N, DPX, NA, Q
        rng = np.random.default_rng(seed)
        R = DPX / 2
        x, y = coords(N, ss); r = np.hypot(x, y)
        p = (r <= R) & (r >= 0.30 * R) & ~struts(x, y, R, strut_w * DPX / 2)
        self.P = p.astype(float).reshape(N, ss, N, ss).mean(axis=(1, 3))
        x, y = coords(N, 4); r = np.hypot(x, y)
        l = (r <= lyot[0] * R) & (r >= lyot[1] * R) & ~struts(x, y, R, lyot_strut_w * DPX / 2)
        self.L = l.astype(float).reshape(N, 4, N, 4).mean(axis=(1, 3))
        self.inside = self.P > 0
        def screen(slope):
            fx = np.fft.fftfreq(N); f = np.hypot(*np.meshgrid(fx, fx)); f[0, 0] = 1
            psd = f ** (-slope); psd[0, 0] = 0
            return np.fft.ifft2(np.sqrt(psd) * (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N)))).real
        ph = screen(3.0); ph -= ph[self.inside].mean(); ph *= phase_rad / ph[self.inside].std()
        am = screen(2.0); am -= am[self.inside].mean(); am *= amp / am[self.inside].std()
        self.ph, self.am = ph * self.inside, am * self.inside
        fx = np.fft.fftfreq(N) * DPX
        self.H = np.exp(-1j * np.pi * Q * np.add.outer(fx ** 2, fx ** 2))
        xf, yf = coords(N); self.rf = np.hypot(xf, yf) / (N / DPX)
        self.OCC = (self.rf > occ).astype(float)
        self.DHm = (self.rf >= dh[0]) & (self.rf <= dh[1]); self.DH = self.DHm.astype(float)
        pitch = DPX / NA; ac = (np.arange(NA) - (NA - 1) / 2) * pitch
        AX, AY = np.meshgrid(ac, ac)
        self.act = np.hypot(AX, AY) <= R + pitch * 0.5
        self.NACT = int(self.act.sum())
        self.sig = 0.65 * pitch
        cx = np.arange(N) - N / 2
        self.gx = np.exp(-0.5 * ((cx[None, :] - ac[:, None]) / self.sig) ** 2)   # NA x N (separable)
        self.I0 = (np.abs(self.ff(self.L * self.fi(self.ff(self.P)))) ** 2).max()

    # shifted FFTs: arrays are centred (pixel N/2 is the origin)
    @staticmethod
    def ff(a): return np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(a)))
    @staticmethod
    def fi(a): return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(a)))
    def prop(self, a, back=False):
        return np.fft.ifft2(np.fft.fft2(a) * (np.conj(self.H) if back else self.H))

    def dm_phase(self, a):
        A = np.zeros((self.NA, self.NA)); A[self.act] = a
        return self.gx.T @ A @ self.gx            # (y, x)

    def field_in(self, tilt=(0.0, 0.0), extra_phase=None):
        """Pupil field. tilt = off-axis position (x, y) in lambda/D."""
        c = np.arange(self.N) - self.N / 2
        X, Y = np.meshgrid(c, c)
        ph = self.ph + 2 * np.pi * (tilt[0] * X + tilt[1] * Y) / self.DPX
        if extra_phase is not None: ph = ph + extra_phase
        return self.P * (1 + self.am) * np.exp(1j * ph)

    def forward(self, a1, a2, E=None, occ=True, lyot=True, dms=True):
        if E is None: E = self.field_in()
        if dms:
            E = E * np.exp(1j * self.dm_phase(a1))
            E = self.prop(self.prop(E) * np.exp(1j * self.dm_phase(a2)), back=True)
        F = self.ff(E)
        if occ: F = F * self.OCC
        Lp = self.fi(F)
        if lyot: Lp = Lp * self.L
        return self.ff(Lp) / np.sqrt(self.I0)

    def contrast(self, a1, a2, **kw):
        I = np.abs(self.forward(a1, a2, **kw)) ** 2
        return I[self.DHm].mean(), I

    def jacobian(self, a1, a2):
        E1 = self.field_in() * np.exp(1j * self.dm_phase(a1))
        t2 = np.exp(1j * self.dm_phase(a2))
        E3 = self.prop(E1) * t2
        post = lambda e3: self.ff(self.L * self.fi(self.OCC * self.ff(self.prop(e3, back=True))))[self.DHm] / np.sqrt(self.I0)
        nDH = int(self.DHm.sum()); G = np.empty((2 * nDH, 2 * self.NACT))
        idx = np.argwhere(self.act)
        for k, (iy, ix) in enumerate(idx):
            hk = np.outer(self.gx[iy], self.gx[ix])
            d1 = post(self.prop(1j * E1 * hk) * t2); d2 = post(1j * E3 * hk)
            G[:nDH, k], G[nDH:, k] = d1.real, d1.imag
            G[:nDH, self.NACT + k], G[nDH:, self.NACT + k] = d2.real, d2.imag
        return G
