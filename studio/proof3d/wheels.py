"""Topic `wheels`: "why don't square wheels work?" "wrong road." The clock and the geometry of the film, and nothing drawn: numpy only.

A wheel with n equal sides and in-radius a (side centre to axle) rolls on a road of upside-down catenaries, y = -a cosh(x / a), one hump a
side, and its axle never goes up or down (Hall and Wagon, "Roads and Wheels", Mathematics Magazine 65, 1992; Robison 1960). With a the same
for every n the tops of the humps, the axle and the flat road of a round wheel (n = 0 here) are all at one height, so shapes and roads can
turn into each other under a moving cart. `check()` proves what the film shows with numbers and raises when it is not so.

Units: a = 1. The axle rides at y = 0, the flat road is y = -1. x runs to the right, the cart rolls that way, wheels turn clockwise."""
import numpy as np

BASE = 3.5254943480781717                                               # between the axles: two humps of the square's road, 4 asinh(1)
TAU = 2 * np.pi


def period(n): return 2 * np.arcsinh(np.tan(np.pi / n)) if n else 0.


def road(n, u):
    """Height of the road of an n-gon at u from the top of a hump."""
    u = np.asarray(u, float)
    if not n: return np.full_like(u, -1.)
    P = period(n); return -np.cosh(u - P * np.round(u / P))


def turn(n, u):
    """How far (radians) an n-gon has turned when its axle is at u; 0 with a side flat on the top of a hump."""
    if not n: return u
    P = period(n); k = np.round(u / P); return k * TAU / n + np.arctan(np.sinh(u - k * P))


def rim(n, b):
    """Distance from the axle to the rim, b radians round from the middle of a side."""
    b = np.asarray(b, float)
    if not n: return np.ones_like(b)
    s = TAU / n; return 1 / np.cos(b - s * np.round(b / s))


def flat_roll(u):
    """A square tipping over its corner on a flat road, u 0..1: (axle x, axle y, angle). Slows to the top, falls, lands with speed."""
    top = .60; f = np.where(u < top, .5 * (1 - (1 - np.minimum(u / top, 1)) ** 1.8), .5 + .5 * np.maximum(0, (u - top) / (1 - top)) ** 1.8); f = .72 * f + .28 * u
    q = f * np.pi / 2; r = np.sqrt(2); return 1 - r * np.cos(np.pi / 4 + q), r * np.sin(np.pi / 4 + q) - 1, q


ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))


class Film:
    """thuds: the times a side slams down (the last is D, the song's landing); marks: when the road changes to 5, 6, 8 sides and to round."""
    MORPH = .30

    def __init__(self, thuds, beat, marks, dur):
        self.thuds, self.D, self.beat, self.dur = list(thuds), thuds[-1], beat, dur; self.v = period(4) / beat; k = len(thuds) - 1; self.xD = 2. * k
        self.brake = dur - 1.05; self.parts = [(4, self.D)] + list(marks); assert self.parts[-1][0] == 0
        self.phase = {4: self.xD + BASE / 2}                             # where a hump of the front wheel is, for each road; the rear wheel finds its own place on it
        for n, t in marks: self.phase[n] = self._x(t, 0.) + BASE / 2
        # the last stretch is stretched a little so that the front wheel stops with a side down, and the turning of each wheel ends on a quarter turn
        self.stop = 0.; end = self._raw_turn(dur - 1e-9, 1); self.stop = float(np.ceil(end / (np.pi / 2) - .15) * np.pi / 2 - end); self.total = self._x(dur, self.stop)
        self.slip = [float(np.round(r / (np.pi / 2)) * np.pi / 2 - r) for r in (self._raw_turn(dur, 0), self._raw_turn(dur, 1))]

    def _x(self, t, stop=None):
        stop = self.stop if stop is None else stop
        if t < self.D: i = max(0, int(np.searchsorted(self.thuds, t, 'right')) - 1); return 2. * i + float(flat_roll((t - self.thuds[i]) / (self.thuds[i + 1] - self.thuds[i]))[0])
        T = self.dur - self.brake; s = min(max(t - self.brake, 0), T); go = min(t, self.brake) - self.D
        return self.xD + self.v * (go + s - s * s / (2 * T)) + stop * ease(t, self.parts[-1][1] + .3, self.dur)

    def x(self, t): return self._x(t)

    def y(self, t):
        if t >= self.D: return 0.
        i = max(0, int(np.searchsorted(self.thuds, t, 'right')) - 1); return float(flat_roll((t - self.thuds[i]) / (self.thuds[i + 1] - self.thuds[i]))[1])

    def mix(self, t):
        """(shape before, shape after, how far 0..1)"""
        if t < self.D: return 4, 4, 1.
        i = max(j for j, (_n, s) in enumerate(self.parts) if t >= s)
        if i == 0: return 4, 4, 1.
        if t > self.dur - .24: return 0, 4, float(ease(t, self.dur - .24, self.dur - .02))
        return self.parts[i - 1][0], self.parts[i][0], float(ease(t, self.parts[i][1], self.parts[i][1] + self.MORPH))

    def _angle(self, n, t, w):
        """Angle of the n-gon under wheel w (0 rear, 1 front), side down = 0."""
        if t < self.D: i = max(0, int(np.searchsorted(self.thuds, t, 'right')) - 1); return float(flat_roll((t - self.thuds[i]) / (self.thuds[i + 1] - self.thuds[i]))[2])
        return float(turn(n, self._x(t) + (w - .5) * BASE - self.phase[n]))

    def _raw_turn(self, t, w):
        """All the turning a wheel has done, without the slip."""
        if t < self.D: i = max(0, int(np.searchsorted(self.thuds, t, 'right')) - 1); return i * np.pi / 2 + self._angle(4, t, w)
        out = (len(self.thuds) - 1) * np.pi / 2
        for j, (n, s) in enumerate(self.parts):
            e = min(t, self.parts[j + 1][1] if j + 1 < len(self.parts) else self.dur)
            if e > s: out += self._angle(n, e, w) - self._angle(n, s, w)
        return out

    def hub(self, t, w):
        """Angle of the painted middle: the turning, plus a few degrees slipped in while the wheel changes shape, so that the last picture is the first."""
        k = np.mean([ease(t, s, s + self.MORPH) for _n, s in self.parts[1:]]); return self._raw_turn(t, w) + self.slip[w] * k

    def rim(self, t, w, m=240):
        """The wheel's outline: (world angle from straight down, anticlockwise; radius), m points, corners always among them."""
        n0, n1, k = self.mix(t); last = t > self.dur - .24
        a0 = self._angle(n0, t, w) if n0 or not last else 0.; a1 = 0. if last else self._angle(n1, t, w); lead = a1 if k >= .5 else a0
        al = np.arange(m) * TAU / m - lead; return al, (1 - k) * rim(n0, al + a0) + k * rim(n1, al + a1)

    def ground(self, t, xs):
        """The road's height at xs."""
        xs = np.asarray(xs, float); D = self.D
        if t <= D - .02: return np.full_like(xs, -1.)
        n0, n1, k = self.mix(t)
        if t > self.dur - .24: return np.full_like(xs, -1.)
        y = (1 - k) * road(n0, xs - self.phase[n0]) + k * road(n1, xs - self.phase[n1])
        far = np.maximum(0, np.abs(xs - self._x(t)) - BASE / 2 - .6); s = np.clip((t - D + .02 - far * .055) / .13, 0, None)      # it opens under the cart and runs outward
        up = np.where(s < 1, s * s * (3 - 2 * np.minimum(s, 1)), 1 + .22 * np.exp(-(s - 1) * .55) * np.sin((s - 1) * 1.7) * np.minimum(1, far)); return -1 + (y + 1) * up

    def cusps(self, t, a, b):
        """x of every place between a and b where the road has a corner."""
        out = []
        if t > self.D - .02:
            n0, n1, k = self.mix(t)
            for n in {n0 if k < 1 else 0, n1 if k > 0 else 0} - {0}: P = period(n); c = self.phase.get(n, 0) + P / 2; j = np.arange(np.ceil((a - c) / P), np.floor((b - c) / P) + 1); out += list(c + j * P)
        return np.array(out)


def check(film=None):
    """Raises unless: the road under each wheel is exactly as far down as the rim (no gap, no bump), rolls without slipping, never cuts into the
    wheel, each dip is as deep as a corner sticks out and has the corner's own angle, and a triangle would hit its road (so it is not shown)."""
    def deepest(n):
        P = period(n); worst = 0
        for u in np.linspace(0, P, 41):
            al = np.linspace(-np.pi * .75, np.pi * .75, 6001); r = rim(n, al + turn(n, u)); worst = max(worst, float((road(n, u + r * np.sin(al)) + r * np.cos(al)).max()))
        return worst
    for n in (4, 5, 6, 8):
        P = period(n); u = np.linspace(-P / 2, P / 2, 4001)[1:-1]
        assert np.abs(-road(n, u) - rim(n, turn(n, u))).max() < 1e-9, n                                         # the axle stays level
        ds = np.hypot(np.diff(u), np.diff(road(n, u))).sum(); assert abs(ds - 2 * np.tan(np.pi / n)) < 2e-3, n  # a hump is as long as a side
        assert abs(-road(n, P / 2) - 1 / np.cos(np.pi / n)) < 1e-9; assert abs(np.sinh(P / 2) - np.tan(np.pi / n)) < 1e-9
        assert deepest(n) < 2e-3, (n, deepest(n))
    assert deepest(3) > .01                                              # a triangle's corner runs into the next hump
    q = np.linspace(0, 1, 2001); y = flat_roll(q)[1]; assert abs(y.max() - (np.sqrt(2) - 1)) < 1e-5 and y.min() > -1e-9          # on a flat road: up 41% and down again
    if film:
        worst = 0
        for t in np.arange(0, film.dur, 1 / 30):
            for w in (0, 1):
                al, r = film.rim(t, w); xa = film.x(t) + (w - .5) * BASE; low = film.ground(t, xa + r * np.sin(al)) - (film.y(t) - r * np.cos(al)); worst = max(worst, float(low.max()))
        a, b = film.rim(0, 1), film.rim(film.dur, 1); assert np.abs(a[1] - b[1]).max() < 1e-6 and all(abs(film.hub(film.dur, w) / (np.pi / 2) - round(film.hub(film.dur, w) / (np.pi / 2))) < 1e-6 for w in (0, 1))
        return worst


def film_of(beats, a, d, end):
    """beats: the song's beat times; a, d, end: the numbers of the first beat, the landing and the last beat. A slam every second beat."""
    t0 = beats[a]; b = (beats[end] - beats[d]) / (end - d); D = beats[d] - t0; at = lambda k: D + k * b
    return Film([beats[i] - t0 for i in range(a, d + 1, 2)], b, [(5, at(12)), (6, at(16)), (8, at(18)), (0, at(20))], round((beats[end] - t0) * 30) / 30)


if __name__ == '__main__':
    import json, os, sys
    B = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'songs/myth-of-sisyphus/song.json')))['beat_times']; i = min(range(len(B)), key=lambda j: abs(B[j] - 40.283))
    f = film_of(B, i - 16, i, i + 28); print('thuds', np.round(f.thuds, 2), 'D', round(f.D, 3), 'dur', f.dur, 'v', round(f.v, 2), 'total', round(f.total, 2), 'stop', round(f.stop, 2), 'slip', np.round(np.degrees(f.slip), 1), 'marks', np.round([m[1] for m in f.parts], 2)); print('deepest overlap in the film', check(f))
