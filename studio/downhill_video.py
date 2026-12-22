#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `downhill`: four optimizers let go on one mountain (2026-12-21).

    python studio/downhill_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/downhill_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Gradient descent, momentum, RMSprop and Adam: the methods that train neural networks, which are named after exactly
this: feel which way is down, take a step. They start side by side at the same height, take one step each at the same
moment, and the first into the lake at the bottom wins, on a bar line. The mountain has pits on the way; an algorithm
that settles in one is stuck there for good, and the screen says so.

Real: every position is the algorithm's own update rule on the mountain's exact gradient, with one setting each
(RULES) that is the same for every mountain. Chosen: the mountain. Of the ones tried, one is kept where the first two
reach the lake close together, the lead changes and somebody gets stuck; which one wins is drawn first.
Knobs: palette, peak (the land's colours), first (who should win, the subject). No voice (Dylan)."""
import math, os, random, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K

RULES = {'gd': dict(lr=0.15), 'momentum': dict(lr=0.022, m=0.9), 'rmsprop': dict(lr=0.095, b=0.9), 'adam': dict(lr=0.105, b1=0.9, b2=0.999)}
NAME = {'gd': 'GRADIENT DESCENT', 'momentum': 'MOMENTUM', 'rmsprop': 'RMSPROP', 'adam': 'ADAM'}
LINE = {'gd': 'always straight downhill', 'momentum': 'builds up speed', 'rmsprop': 'same stride on any slope', 'adam': 'speed and stride, both'}
ORDER = ['gd', 'momentum', 'rmsprop', 'adam']
X, Z0, Z1, BANK = 11.0, -19.0, 14.0, 9.4                               # the land: x -X..X, z Z0 (far, high) .. Z1 (near, low)
LAKE, LAKE_R, START_Z = (0.0, 7.6), 0.95, -8.6


class Land:
    """height(x, z) = a slope to the lake, a basin round it, a bank behind it + hills and pits (gaussians). grad() is exact."""
    def __init__(self, seed):
        r = random.Random(seed); self.b = []
        for _ in range(9): self.b.append((r.uniform(-4.6, 4.6), r.uniform(-7.0, 5.2), r.uniform(0.8, 1.7), r.uniform(0.9, 1.6)))           # hills
        for _ in range(5): self.b.append((r.uniform(-4.2, 4.2), r.uniform(-5.8, 4.6), -r.uniform(0.8, 1.7), r.uniform(0.7, 1.15)))       # pits
        self.b = np.array(self.b)

    def height(self, x, z):
        x, z = np.asarray(x, float), np.asarray(z, float); h = 0.44 * (10.5 - z) + 0.035 * x * x + 0.3 * np.clip(z - BANK, 0, None) ** 2
        d = (x - LAKE[0]) ** 2 + (z - LAKE[1]) ** 2; h = h - 2.4 * np.exp(-d / (2 * 2.3 ** 2))
        for bx, bz, a, s in self.b: h = h + a * np.exp(-((x - bx) ** 2 + (z - bz) ** 2) / (2 * s * s))
        o = np.clip((np.abs(x) - 5.2) / 1.6, 0, None); return h + 4.5 * (1 - np.exp(-o * o)) - 0.035 * np.clip(x * x - 27, 0, None)                    # the valley's sides, level past them

    def grad(self, x, z):
        gx, gz = 0.07 * x, -0.44; dx, dz = x - LAKE[0], z - LAKE[1]; e = 2.4 * math.exp(-(dx * dx + dz * dz) / (2 * 2.3 ** 2)) / 2.3 ** 2
        gx += e * dx; gz += e * dz
        if z > BANK: gz += 0.6 * (z - BANK)
        for bx, bz, a, s in self.b:
            g = -a * math.exp(-((x - bx) ** 2 + (z - bz) ** 2) / (2 * s * s)) / (s * s); gx += g * (x - bx); gz += g * (z - bz)
        o = (abs(x) - 5.2) / 1.6
        if o > 0: gx += 9.0 * o * math.exp(-o * o) / 1.6 * math.copysign(1, x)
        if x * x > 27: gx -= 0.07 * x
        return gx, gz


def descend(land, kind, x, z, steps):
    """Every position from the start, one update a step; stops where it reaches the lake."""
    q = RULES[kind]; mx = mz = vx = vz = 0.0; out = [(x, z)]
    for t in range(1, steps + 1):
        gx, gz = land.grad(x, z)
        if kind == 'gd': x -= q['lr'] * gx; z -= q['lr'] * gz
        elif kind == 'momentum': mx = q['m'] * mx + gx; mz = q['m'] * mz + gz; x -= q['lr'] * mx; z -= q['lr'] * mz
        elif kind == 'rmsprop':
            vx = q['b'] * vx + (1 - q['b']) * gx * gx; vz = q['b'] * vz + (1 - q['b']) * gz * gz; x -= q['lr'] * gx / (math.sqrt(vx) + 1e-8); z -= q['lr'] * gz / (math.sqrt(vz) + 1e-8)
        else:
            mx = q['b1'] * mx + (1 - q['b1']) * gx; mz = q['b1'] * mz + (1 - q['b1']) * gz; vx = q['b2'] * vx + (1 - q['b2']) * gx * gx; vz = q['b2'] * vz + (1 - q['b2']) * gz * gz
            c1, c2 = 1 - q['b1'] ** t, 1 - q['b2'] ** t; x -= q['lr'] * (mx / c1) / (math.sqrt(vx / c2) + 1e-8); z -= q['lr'] * (mz / c1) / (math.sqrt(vz / c2) + 1e-8)
        out.append((x, z))
        if math.hypot(x - LAKE[0], z - LAKE[1]) < LAKE_R: break
    return out


def level_starts(land):
    """Four points side by side at one height near the top."""
    xs = [-1.8, -0.6, 0.6, 1.8]; want = float(np.mean([land.height(x, START_Z) for x in xs])); out = []
    for x in xs:
        zs = np.linspace(-10.4, -6.8, 400); h = land.height(np.full(400, x), zs); out.append((x, float(zs[int(np.argmin(np.abs(h - want)))])))
    return out if max(abs(float(land.height(*p)) - want) for p in out) < 0.03 else None


def draw_lots(seed, want=None, tries=700, cap=300):
    r = random.Random(seed); best = None
    for _ in range(tries):
        s = r.randrange(1 << 30); land = Land(s); st = level_starts(land)
        if st is None: continue
        who = ORDER[:]; random.Random(s).shuffle(who)                                       # which lane each gets
        runs = {k: descend(land, k, *st[j], cap) for j, k in enumerate(who)}
        home = [k for k in who if math.hypot(runs[k][-1][0] - LAKE[0], runs[k][-1][1] - LAKE[1]) < LAKE_R]
        if len(home) < 2: continue
        home.sort(key=lambda k: len(runs[k])); a, b = len(runs[home[0]]) - 1, len(runs[home[1]]) - 1
        if not 70 <= a <= 260 or a == b: continue
        far = {k: np.array([math.hypot(p[0] - LAKE[0], p[1] - LAKE[1]) for p in (runs[k] + [runs[k][-1]] * (a + 1))[:a + 1]]) for k in who}
        lead = np.argmin(np.stack([far[k] for k in who]), 0); ch = int((np.diff(lead) != 0).sum()); late = who[int(lead[int(a * 0.8)])] != home[0]
        stuck = [k for k in who if k not in home and np.ptp(far[k][int(a * 0.75):]) < 0.5]
        sc = 1.6 * (want == home[0]) - 8 * min(0.4, (b - a) / a) + 0.3 * min(ch, 5) + 0.8 * late + 0.9 * (1 <= len(stuck) <= 2)
        if best is None or sc > best[0]: best = (sc, s, land, who, runs, home, a, ch, stuck)
    if best is None: raise SystemExit(3)
    return best[1:]


def plan(song_dir, seed, t0):
    import race3d as R
    r = random.Random(seed * 7919 + 5); pal = K.pick('palette', sorted(R.PALETTES), r); peak = K.pick('peak', ['dusk', 'ice', 'ember'], r); want = K.pick('first', ORDER, r)
    s, land, who, runs, home, a, ch, stuck = draw_lots(seed, want); c = R.Clock(song_dir, t0); sp = c.spec(seed, pal); G = (110, 140)
    xs, zs = np.linspace(-X, X, G[0]), np.linspace(Z0, Z1, G[1]); gx, gz = np.meshgrid(xs, zs); H = land.height(gx, gz)
    lanes = []
    for k in who:
        p = runs[k][:a + 2]; far = [math.hypot(x - LAKE[0], z - LAKE[1]) for x, z in p]
        lanes.append(dict(name=NAME[k], line=LINE[k], path=[[round(x, 3), round(float(land.height(x, z)), 3), round(z, 3)] for x, z in p], far=[round(v, 2) for v in far], won=k == home[0], stuck=k in stuck))
    sp.update(mode='hill', lanes=lanes, steps=a, tick=c.ticks(a), grid=dict(w=G[0], h=G[1], x=X, z0=Z0, z1=Z1, y=[round(float(v), 3) for v in H.ravel()]), lake=[LAKE[0], round(float(land.height(*LAKE)), 3), LAKE[1], LAKE_R], peak=peak)
    return sp, c.ts, dict(land=s, winner=home[0], steps=a, runner_up=(home[1], len(runs[home[1]]) - 1), lead_changes=ch, stuck=stuck)


if __name__ == '__main__':
    import race3d; race3d.cli(plan)
