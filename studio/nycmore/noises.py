"""The films' own noises, all made here (no samples): wings, a coo, a beak, a pop, a horn, water. Every maker returns mono at SR."""
import math
import numpy as np
SR = 48000
_r = np.random.RandomState(7)
X = lambda s: np.arange(int(s * SR)) / SR


def filt(y, fc, kind='low', order=2):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(order, fc, kind, fs=SR, output='sos'), y, axis=0)


def hiss(s, lo, hi): y = filt(filt(_r.normal(0, 1, int(s * SR)), hi), lo, 'high', 1); return y / (np.abs(y).max() + 1e-9)
def glide(x, f): return np.sin(2 * np.pi * np.cumsum(f) / SR)
def whoosh(s=.5, lo=180, hi=2600, at=.5): x = X(s) / s; return hiss(s, lo, hi) * np.where(x < at, (x / at) ** 2.2, ((1 - x) / (1 - at)) ** 1.6)
def wing(s=.15): x = X(s) / s; return hiss(s, 160, 1500) * np.sin(np.pi * x) ** 1.5 + .4 * np.sin(2 * np.pi * 78 * x * s) * np.exp(-x * 5)
def snap(): x = X(.09); return hiss(.09, 1500, 9000) * np.exp(-x * 160) + .8 * np.sin(2 * np.pi * 1450 * x) * np.exp(-x * 120) + .5 * np.sin(2 * np.pi * 620 * x) * np.exp(-x * 90)
def coo(k=1.0):
    """hoo-hoo-HOOOo: a pigeon's throat."""
    out = np.zeros(int(1.0 * SR))
    for t, d, f0, f1, g in ((0, .16, 330, 300, .55), (.19, .17, 340, 305, .7), (.39, .46, 325, 285, 1.0)): x = X(d); u = x / d; f = (f0 + (f1 - f0) * u + 26 * np.sin(np.pi * u)) * k; e = np.sin(np.pi * np.minimum(1, u * 1.02)) ** .7; y = (glide(x, f) + .28 * glide(x, 2 * f) + .10 * glide(x, 3 * f)) * e * (1 + .35 * np.sin(2 * np.pi * 27 * x)); i = int(t * SR); out[i:i + len(y)] += g * y
    return out / np.abs(out).max()
def pop(): x = X(.35); return hiss(.35, 300, 12000) * np.exp(-x * 60) * 1.0 + .9 * np.sin(2 * np.pi * (170 * x - 190 * x * x)) * np.exp(-x * 26) + .25 * hiss(.35, 100, 900) * np.exp(-x * 12)
def squeak(s=.45): x = X(s); u = x / s; f = 520 + 520 * u + 60 * np.sin(2 * np.pi * 31 * x); y = np.tanh(3 * glide(x, f)) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 47 * x + 5 * u))); return filt(filt(y, 5200), 500, 'high') * np.sin(np.pi * u) ** .5
def boing(f=120, s=.6): x = X(s); return (glide(x, f * (1 + .9 * np.exp(-x * 9)) * (1 + .10 * np.sin(2 * np.pi * 17 * x) * np.exp(-x * 4))) + .35 * glide(x, 2.02 * f * (1 + .7 * np.exp(-x * 11)))) * np.exp(-x * 6)
def clunk(): x = X(.3); return .8 * np.sin(2 * np.pi * 96 * x) * np.exp(-x * 20) + .5 * np.sin(2 * np.pi * 412 * x) * np.exp(-x * 38) + .4 * hiss(.3, 400, 5000) * np.exp(-x * 70)
def ding(f=1318, s=1.6): x = X(s); return sum(g * np.sin(2 * np.pi * f * m * x) * np.exp(-x * d) for m, g, d in ((1, 1, 3.2), (2.76, .5, 5.5), (5.4, .28, 9), (.5, .25, 3))) / 1.6 + .25 * hiss(s, 3000, 12000) * np.exp(-x * 200)
def plop(): x = X(.2); return np.sin(2 * np.pi * (150 * x - 160 * x * x)) * np.exp(-x * 24) + .35 * hiss(.2, 300, 3000) * np.exp(-x * 60)
def fall(s=1.7): x = X(s); u = x / s; return glide(x, 1500 * (300 / 1500) ** u) * np.sin(np.pi * np.minimum(1, u * 1.01)) ** .4 * (1 + .15 * np.sin(2 * np.pi * 6 * x))
def wind(s, seed=0): x = X(s); y = hiss(s, 120, 900); return y * (.6 + .4 * np.sin(2 * np.pi * .7 * x + seed))
def horn(s=1.6, f=138.6):
    """A ferry's horn: two big reeds and the air behind them."""
    x = X(s); e = np.minimum(1, x / .09) * np.minimum(1, (s - x) / .22); y = sum(np.sin(2 * np.pi * f * r * k * x + .2 * k) * a for r in (1, 1.26) for k, a in ((1, 1), (2, .7), (3, .55), (4, .35), (5, .25), (6, .14), (8, .08))); y = np.tanh(y * .5) + .07 * hiss(s, 300, 4000); return y * e
def engine(s, f=27.0): x = X(s); return filt(np.tanh(2.2 * np.sin(2 * np.pi * f * x) + .8 * np.sin(2 * np.pi * f * 2.01 * x)) + .5 * hiss(s, 40, 260), 240) * (1 + .1 * np.sin(2 * np.pi * 3.1 * x))
def sea(s, seed=0): x = X(s); return hiss(s, 250, 5200) * (.45 + .3 * np.sin(2 * np.pi * .31 * x + seed) + .25 * np.sin(2 * np.pi * .53 * x + 2 * seed))
def slide(s=.6): x = X(s); u = x / s; return hiss(s, 700, 4200) * np.sin(np.pi * u) ** .6 * (1 + .5 * np.sin(2 * np.pi * 60 * x))
def steps(n=14, s=1.0, seed=1):
    g = np.random.RandomState(seed); out = np.zeros(int((s + .3) * SR))
    for t in np.sort(g.uniform(0, s, n)): x = X(.13); y = np.sin(2 * np.pi * g.uniform(70, 125) * x) * np.exp(-x * 34) + .35 * hiss(.13, 250, 2500) * np.exp(-x * 60); i = int(t * SR); out[i:i + len(y)] += y * g.uniform(.5, 1)
    return out
def click(): x = X(.05); return hiss(.05, 2500, 11000) * np.exp(-x * 220) + .5 * np.sin(2 * np.pi * 2300 * x) * np.exp(-x * 180)


class Track:
    def __init__(self, n): self.y = np.zeros((n + 4 * SR, 2)); self.n = n
    def add(self, t, y, g=.2, pan=0.0, centre=False):
        """centre: t is the middle of the sound, not its start."""
        i = int(round((t - (len(y) / SR / 2 if centre else 0)) * SR)); y = y[max(0, -i):]; i = max(0, i); y = y[:max(0, len(self.y) - i)]; self.y[i:i + len(y), 0] += y * g * math.sqrt((1 - pan) / 2) * 1.414; self.y[i:i + len(y), 1] += y * g * math.sqrt((1 + pan) / 2) * 1.414
    def out(self, loop=True):
        a = self.y[:self.n].copy(); r = self.y[self.n:self.n + min(self.n, 4 * SR)]
        if loop: a[:len(r)] += r                             # what rings on past the end rings on over the start
        return a
