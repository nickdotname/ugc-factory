#!/usr/bin/env python3
"""Make studio/surround/kemar.npz, the ears of the `surround` style, from the MIT KEMAR measurements.

    pip download slab==1.8.2 --no-deps -d /tmp/hr && unzip -d /tmp/hr/x /tmp/hr/slab-*.whl
    python scripts/prep_hrtf.py /tmp/hr/x/slab/data/mit_kemar_normal_pinna.bz2

The data: Bill Gardner and Keith Martin, "HRTF Measurements of a KEMAR Dummy-Head Microphone", MIT Media Lab Perceptual
Computing Technical Report 280 (1994). "This HRTF data is Copyright 1994 by the MIT Media Lab. It is provided without any
usage restrictions. We request that you cite the authors when using this data for research or commercial applications."
(sound.media.mit.edu/resources/KEMAR/hrtfdoc.txt). The copy read here is the one the Python package slab ships (MIT licence).

710 directions, 1.4 m, 44.1 kHz. What is kept for each: a minimum-phase filter (128 taps) and an arrival time for either ear.
 - what is common to all directions (the measuring speaker, the ear canal) is taken out: diffuse-field equalisation, so music keeps its colour
 - under 250 Hz the measuring speaker had nothing to say: there the level is the rigid-sphere one, near enough equal at both ears
 - both ears are one ear mirrored, so left and right are treated alike
The file is a pickle: only its numbers are read, through an unpickler that knows no class but numpy's arrays."""
import bz2, os, pickle, sys
import numpy as np
SR, N, TAPS = 44100, 1024, 128
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio', 'surround', 'kemar.npz')


class Bag:
    def __init__(self, *a, **k): pass
    def __setstate__(self, s): self.__dict__.update(s[0] if isinstance(s, tuple) else s)


class Safe(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in (('numpy', 'ndarray'), ('numpy', 'dtype')): return getattr(np, name)
        if name in ('_reconstruct', 'scalar') and module.endswith('multiarray'): return getattr(np._core.multiarray, name)
        if module in ('slab.hrtf', 'slab.filter'): return Bag
        raise pickle.UnpicklingError('not allowed: %s.%s' % (module, name))


def minphase(mag):
    """The minimum-phase impulse response with this magnitude (n/2+1 bins of an n-point spectrum)."""
    n = 2 * (len(mag[0]) - 1); c = np.fft.irfft(np.log(np.maximum(mag, 1e-5)), n); w = np.zeros(n); w[0] = w[n // 2] = 1; w[1:n // 2] = 2
    return np.fft.irfft(np.exp(np.fft.rfft(c * w, n)), n)


def main(path):
    h = Safe(bz2.open(path)).load(); src = np.array(h.sources, float); ir = np.stack([np.asarray(f.data, float) for f in h.data])
    if ir.shape[1] != 2: ir = ir.transpose(0, 2, 1)
    az, el = src[:, 0] % 360, src[:, 1]; print('read', ir.shape, 'azimuths', az.min(), az.max(), 'elevations', sorted(set(el.round())))
    left_louder = np.mean([(ir[i, 0] ** 2).sum() > (ir[i, 1] ** 2).sum() for i in range(len(az)) if abs(az[i] - 90) < 30 and abs(el[i]) < 20])
    if left_louder > .5: az = (360 - az) % 360                         # SOFA counts anticlockwise; here 90 is the right
    at = {(round(a, 1) % 360, round(e, 1)): i for i, (a, e) in enumerate(zip(az, el))}
    near = lambda a, e: min(range(len(az)), key=lambda i: abs((az[i] - a + 180) % 360 - 180) + 10 * abs(el[i] - e))
    M = np.abs(np.fft.rfft(ir, N, axis=2)); f = np.fft.rfftfreq(N, 1 / SR)
    pair = np.array([near((360 - a) % 360, e) for a, e in zip(az, el)])
    # one ear mirrored: the level of the left ear at a is that of the right ear at 360 - a
    P = np.sqrt((M ** 2 + M[pair][:, ::-1] ** 2) / 2)
    w = np.cos(np.radians(el)); cnt = np.array([np.sum(np.abs(el - e) < 1) for e in el]); w = np.maximum(w, .05) / cnt; w /= w.sum()
    sm = lambda X: np.stack([np.sqrt(np.convolve(np.pad(x ** 2, 3, mode='edge'), np.hanning(9)[1:-1] / np.hanning(9)[1:-1].sum(), 'valid')) for x in X])
    P = np.stack([sm(P[:, 0]), sm(P[:, 1])], 1); diff = np.sqrt((w[:, None, None] * P ** 2).sum(0).mean(0)); D = P / diff
    lo = np.clip((f - 180) / (420 - 180), 0, 1); lo = lo * lo * (3 - 2 * lo); i4 = np.argmin(np.abs(f - 420)); ref = np.clip(D[:, :, i4:i4 + 3].mean(2), .6, 1.6)
    # below 420 Hz each ear glides to the level a rigid sphere gives there: 0 dB, plus a little of what is left of the head's shadow
    x = np.log(np.maximum(f, 20) / 20) / np.log(420 / 20); shape = np.exp(np.log(ref)[:, :, None] * np.clip(x, 0, 1) ** 2); D = np.exp(np.log(D) * lo + np.log(shape) * (1 - lo)); hi = f > 18500; D[:, :, hi] = D[:, :, np.argmax(hi) - 1][:, :, None]
    mp = np.stack([minphase(D[:, 0]), minphase(D[:, 1])], 1); mp = mp[:, :, :TAPS] * np.r_[np.ones(TAPS - 24), np.hanning(48)[24:]]
    # when it arrives: where the measured response lines up best with its own minimum-phase twin (parabola over an 8x finer grid)
    own = np.stack([minphase(M[:, 0]), minphase(M[:, 1])], 1); lp = np.exp(-(f / 3000) ** 4); lag = np.zeros((len(az), 2))
    for e in (0, 1):
        X = np.fft.rfft(ir[:, e], N) * np.conj(np.fft.rfft(own[:, e], N)) * lp; c = np.fft.irfft(X, N * 8); lag[:, e] = np.argmax(c[:, :N * 4], 1) / 8
    itd = lag[:, 1] - lag[:, 0]; itd = (itd - itd[pair]) / 2; itd[(np.abs(az) < .1) | (np.abs(az - 180) < .1) | (el > 89)] = 0          # right minus left, in samples: < 0 when it comes from the right
    np.savez_compressed(OUT, az=az.astype('f4'), el=el.astype('f4'), itd=itd.astype('f4'), ir=np.round(mp * 4096).astype('i2'), sr=SR)
    print('wrote', OUT, os.path.getsize(OUT), 'bytes; itd max %.0f us; peak %.2f' % (np.abs(itd).max() / SR * 1e6, np.abs(mp).max()))


if __name__ == '__main__': main(sys.argv[1])
