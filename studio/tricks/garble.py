"""A sung line with the voice taken out of it: how loud it is in each of N bands, played on N plain tones. Nothing else is left.

The first time it is a chord of whistles. Hear the line itself once, hear the same whistles again, and the words are in them: "pop-out", the
sudden clearness of degraded speech once you know what is said (M. H. Davis et al., "Lexical information drives perceptual learning of distorted
speech", J. Exp. Psychol. General 134(2), 222-241, 2005; the vocoder: Shannon et al., Science 270, 303-304, 1995; tones for noise: Dorman, Loizou
and Rainey, JASA 102, 2403, 1997). The tones are the notes of the song's own chord nearest to each band's middle, so it is also in tune."""
import math, os, sys
import numpy as np
from scipy import signal as sg
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)] + [os.path.join(os.path.dirname(HERE), d) for d in ('crowd', 'mathviz', 'csviz')]
import sound as SND
SR = SND.SR; LO, HI = 140., 6500.


def edges(n):
    """n bands of equal length along the inner ear between LO and HI (Greenwood 1990)."""
    g = lambda f: math.log10(f / 165.4 + .88) / 2.1; return np.array([165.4 * (10 ** (2.1 * x) - .88) for x in np.linspace(g(LO), g(HI), n + 1)])


def chord(y):
    """The three pitch classes that sound most in y: the notes the tones may take."""
    import librosa
    c = librosa.feature.chroma_cqt(y=y.mean(1).astype(np.float32), sr=SR).mean(1); return sorted(int(i) for i in np.argsort(c)[-3:])


def tones(n, pcs):
    e = edges(n); mid = np.sqrt(e[1:] * e[:-1]); mid[0] = max(mid[0], 330.) ; notes = np.array([440 * 2 ** ((m - 69) / 12) for m in range(48, 121) if m % 12 in pcs]); out = []       # the lowest is kept where a phone still plays it
    for m in mid:                                                                             # always upwards; where the chord has no note left in a band, its own middle
        q = [f for f in notes if not out or f > out[-1] * 1.01]; f = min(q, key=lambda f: abs(math.log(f / m))) if q else m; out.append(f if abs(math.log(f / m)) < .35 or len(out) == 0 else max(m, out[-1] * 1.06))
    return np.array(out)


def bands(v, n, smooth=32.):
    """How loud v (mono) is in each band, a value a sample."""
    e = edges(n); lp = sg.butter(2, smooth, fs=SR, output='sos'); return np.stack([np.maximum(0, sg.sosfiltfilt(lp, np.abs(sg.sosfiltfilt(sg.butter(4, [a, b], 'band', fs=SR, output='sos'), v)))) for a, b in zip(e[:-1], e[1:])])


def garble(v, n, pcs, smooth=32., hiss=0):
    """v (mono) -> (the whistles, the bands' levels, the tones in Hz). hiss: how many of the top bands are noise, for the s and the t."""
    E = bands(v, n, smooth); f = tones(n, pcs); t = np.arange(len(v)) / SR; tilt = np.sqrt(edges(n)[1:] / edges(n)[1]) ** .35; rng = np.random.default_rng(3); ed = edges(n); car = [np.sin(2 * np.pi * q * t + k * 2.4) if k < n - hiss else 1.6 * SND.band(rng.normal(0, 1, len(v)), 'band', [ed[k], ed[k + 1]]) / math.sqrt((ed[k + 1] - ed[k]) / (SR / 2)) * .7 for k, q in enumerate(f)]; y = sum(g * e * c for g, e, c in zip(tilt, E, car)); return y, E, f
