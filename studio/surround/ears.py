"""Two ears for the `surround` style: a sound put at an angle round your head, for headphones.

    E = Ears(); y = E.render(x, az, el)      # x: n samples (mono); az, el: degrees, one number or one per hop of 256 samples -> n x 2

az: 0 ahead, 90 to the right, 180 behind, -90 (270) to the left; el: 90 overhead, -40 the lowest measured. The filters are measured, not
modelled: kemar.npz, made by scripts/prep_hrtf.py from Gardner and Martin's MIT KEMAR measurements (1994, free of usage restrictions; cite them).
Every hop gets the filter pair for where the sound is at that moment (between measured directions: the three around it, weighted; the
arrival times too), laid over the next with Hann windows, so something can fly round a head without a click."""
import os
import numpy as np
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__))
SR, HOP, NF = 44100, 256, 1024
rad = np.radians


def unit(az, el): az, el = rad(np.asarray(az, float)), rad(np.asarray(el, float)); return np.stack([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)], -1)      # x right, y up, z ahead


class Ears:
    def __init__(self):
        d = np.load(os.path.join(HERE, 'kemar.npz')); self.ir = d['ir'].astype(np.float32) / 4096; self.itd = d['itd']; self.v = unit(d['az'], d['el']); self.tri = ConvexHull(self.v).simplices
        self.inv = np.linalg.inv(np.stack([self.v[self.tri[:, k]] for k in range(3)], 2)); self.H = np.fft.rfft(self.ir, NF, axis=2).astype(np.complex64); self.w = 2j * np.pi * np.arange(NF // 2 + 1) / NF

    def at(self, az, el):
        """For m directions: (indices m x 3, weights m x 3)."""
        u = unit(np.atleast_1d(az), np.atleast_1d(el)); g = np.einsum('tij,mj->mti', self.inv, u); t = np.argmax(g.min(2), 1); m = np.arange(len(u)); w = np.maximum(g[m, t], 0); return self.tri[t], (w / w.sum(1, keepdims=True)).astype(np.float32)

    def spectra(self, az, el, extra=0.0):
        """The two ears' filters for m directions: m x 2 x bins. extra: samples both wait."""
        i, w = self.at(az, el); H = np.einsum('mk,mkeb->meb', w, self.H[i]); d = (w * self.itd[i]).sum(1); lag = 24 + np.stack([-d / 2, d / 2], 1) + extra; return H * np.exp(-self.w[None, None] * lag[:, :, None]).astype(np.complex64)

    def render(self, x, az, el, out=None, gain=1.0):
        n = len(x); m = n // HOP + 2; y = np.zeros((n + NF + HOP, 2), np.float32) if out is None else out; hop = lambda a: np.resize(np.asarray(a, float), m) if np.ndim(a) == 0 or np.size(a) == 1 else np.pad(np.asarray(a, float)[:m], (0, max(0, m - np.size(a))), mode='edge')
        still = np.ptp(np.atleast_1d(az)) < 1e-6 and np.ptp(np.atleast_1d(el)) < 1e-6; win = np.hanning(2 * HOP + 1)[:-1].astype(np.float32); p = np.pad(np.asarray(x, np.float32), (HOP, 3 * HOP)); A, L = hop(az), hop(el); fixed = self.spectra(A[:1], L[:1]) if still else None
        for a in range(0, m, 256):
            b = min(m, a + 256); seg = np.lib.stride_tricks.sliding_window_view(p, 2 * HOP)[a * HOP:(b - 1) * HOP + 1:HOP][:b - a]; b = a + len(seg)
            if not np.abs(seg).max() > 1e-7: continue
            Y = np.fft.irfft(np.fft.rfft(seg * win, NF, axis=1)[:, None] * (fixed if still else self.spectra(A[a:b], L[a:b])), NF, axis=2).astype(np.float32) * gain
            for k in range(b - a):      # block k is centred on sample (a + k) * HOP
                s = (a + k - 1) * HOP; q = max(0, -s); e = min(len(y), s + NF); y[s + q:e] += Y[k, :, q:e - s].T
        return y[:n] if out is None else y


def sphere_ild(f, theta, r=1.4, a=.0875, c=343.0):
    """How much louder (dB) a rigid sphere's near ear is than its far one, for a source at `theta` degrees off the front (Duda and Martens
    1998, by the series). Theory to hold the measured ears against."""
    from scipy.special import spherical_jn, spherical_yn, eval_legendre
    k = 2 * np.pi * f / c; h = lambda n, z, d=False: spherical_jn(n, z, d) - 1j * spherical_yn(n, z, d)
    def p(ang): return abs(sum((2 * n + 1) * eval_legendre(n, np.cos(rad(ang))) * h(n, k * r) / h(n, k * a, True) for n in range(int(k * a * 1.5) + 14)))
    return 20 * np.log10(p(90 - theta) / p(90 + theta))


woodworth = lambda theta, a=.0875, c=343.0: a / c * (rad(theta) + np.sin(rad(theta))) * 1e6      # us, for |theta| <= 90, high frequencies
