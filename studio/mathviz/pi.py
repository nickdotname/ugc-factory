"""Algorithm Races: four ways to find pi, one step each on the same clock. Which gets 3.14159 first?
python studio/mathviz/pi.py out.mp4 [--seed N] [--beats 44|24] [--frames a,b,c]

Four lanes, the same number of steps each (a step: one polygon doubling, one term of a series, or 20 darts):
  Archimedes    a hexagon in a circle, its sides doubled each step (s' = sqrt(2 - sqrt(4 - s^2)), no pi used): its
                half-perimeter is the estimate. 3.14159 at 8 doublings (1,536 sides).
  Nilakantha    3 + 4/(2*3*4) - 4/(4*5*6) + ... : 3.14159 for good from term 46.
  Leibniz       4 - 4/3 + 4/5 - ... : still 3.1 something at the end (it needs ~200,000 terms).
  darts         random darts in a square: 4 x the share inside the quarter circle; wobbles, never settles.
A lane "has" 3.14159 when its estimate rounds to it and stays there; every number on screen is computed. The clock
speeds up, for all four alike: Archimedes lands half way, Nilakantha on a bar line (beat 16 of 24, 28 of 44); at
the end the two that never got there show where they are and what they would need. Loops into frame 0 (24 beats).
"""
import sys, os, math, random
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

SLUG, B0, SEED = conf('talk', 32)
ST = Style(SEED)
SHORT = short(); Q = lambda long, brief: brief if SHORT else long
CL = Clock(SLUG, B0, Q(44, 24), loop=SHORT)
TITLE, CD, RACE0, NILA_AT, OVER = Q(4.0, 2.4), Q(4, 3), Q(8.0, 6.0), Q(28.0, 16.0), Q(31.0, 17.0)
CREDIT = credit(SLUG, SEED)
BG = background(ST); FONT = FONTS[ST.font]
def mix(c1, c2, t): return tuple(int(a * (1 - t) + b * t) for a, b in zip(c1, c2))
PI = math.pi; TARGET = '3.14159'
NAMES = ['archimedes', 'nilakantha', 'leibniz', 'darts']
LABEL = {'archimedes': 'Archimedes', 'nilakantha': 'Nilakantha series', 'leibniz': 'Leibniz series', 'darts': 'random darts'}
UNIT = {'archimedes': 'doublings', 'nilakantha': 'terms', 'leibniz': 'terms', 'darts': 'darts'}
ORDER = NAMES[:]; random.Random(SEED * 3 + 1).shuffle(ORDER)
ORDER = K.pick('lanes', ['shuffled', 'fixed'], random.Random(SEED)) == 'fixed' and NAMES or ORDER
DUO = duo_pick(SEED)                          # the duo (studio/duo.py) on the podium: one beside 1st, the other beside 2nd


def traces(steps):
    """Each method's estimate after every step (index 0: before any step)."""
    out = {}
    s, n, a = 1.0, 6, [3.0]; polys = [6]
    for _ in range(steps):
        if n < 400000: s = math.sqrt(2 - math.sqrt(4 - s * s)); n *= 2
        a.append(n * s / 2); polys.append(n)
    out['archimedes'] = a; out['polys'] = polys
    x, b = 3.0, [3.0]
    for t in range(1, steps + 1): k = 2 * t; x += (1 if t % 2 else -1) * 4 / (k * (k + 1) * (k + 2)); b.append(x)
    out['nilakantha'] = b
    x, c = 0.0, [0.0]
    for t in range(steps): x += (-1) ** t * 4 / (2 * t + 1); c.append(x)
    out['leibniz'] = c
    r = np.random.RandomState((SEED * 7 + 5) % 2**32); pts = r.rand(steps * 20, 2); inside = (pts ** 2).sum(1) <= 1
    d = [0.0] + [4 * inside[:20 * t].mean() for t in range(1, steps + 1)]
    out['darts'] = d; out['dart_pts'] = pts; out['dart_in'] = inside
    return out


def got_it(x): return abs(x - PI) < 5e-6 and ('%.5f' % x) == TARGET


def first_stable(seq):
    f = None
    for t, x in enumerate(seq):
        if got_it(x):
            if f is None: f = t
        else: f = None
    return f


STEPS = 400
TR = traces(STEPS)
FIRST = {nm: first_stable(TR[nm]) for nm in NAMES}                     # archimedes 8, nilakantha 46, others None
# The clock speeds up, the same in every lane, so the 8th step lands half way (at a steady rate Archimedes won a beat after GO
# and the other seven tenths of the race had no question left in it, 2026-12-21): steps done at u = 0..1 of the race are
# N ((1 + SPEED)^u - 1) / SPEED, which is N at u = 1 and FIRST[archimedes] at u = 0.5.
_N = FIRST['nilakantha']; SPEED = (_N / FIRST['archimedes'] - 1) ** 2 - 1
def step_at_u(u): return _N * ((1 + SPEED) ** u - 1) / SPEED
def beat_of_step(n): return RACE0 + (NILA_AT - RACE0) * math.log(1 + SPEED * n / _N) / math.log(1 + SPEED)
FIN = {nm: (beat_of_step(FIRST[nm]) if FIRST[nm] is not None else None) for nm in NAMES}
PLACE = {nm: k + 1 for k, nm in enumerate(sorted([n for n in NAMES if FIN[n]], key=lambda n: FIN[n]))}
LAST_STEP = int(step_at_u((OVER - RACE0) / (NILA_AT - RACE0)))
HITS = {round(FIN[nm] * 2) / 2: 0.7 for nm in NAMES if FIN[nm]}; HITS.update({RACE0: 0.9})
LANE_Y0, LANE_H, GAP = 468, 236, 14
COL = {nm: c for nm, c in zip(NAMES, (ST.a, ST.b, ST.c, ST.d))}


def steps_at(kb): return 0 if kb < RACE0 else min(STEPS, int(step_at_u((kb - RACE0) / (NILA_AT - RACE0)) + 1e-6))


def digits(c, x, cx, cy, col, size, done):
    """The estimate in mono, the digits that agree with pi in the lane's colour, the rest muted."""
    s = '%.7f' % x if x else '0.0000000'; p = '%.7f' % PI; k = 0
    while k < len(s) and s[k] == p[k]: k += 1
    fn = F(MONO, size); full = text(s, fn, ST.muted); paste(c, full, cx + full.shape[1] / (2 * SS), cy)
    if k:
        good = text(s[:k], fn, col); paste(c, good, cx + good.shape[1] / (2 * SS), cy)


def visual(c, nm, n, x0, y0, sz, kick):
    col = COL[nm]; box = np.array([[x0, y0], [x0 + sz, y0], [x0 + sz, y0 + sz], [x0, y0 + sz]])
    if nm == 'archimedes':
        cx, cy, r = x0 + sz / 2, y0 + sz / 2, sz / 2 - 6
        circle(c, (cx, cy), r, ST.muted, 2)
        m = TR['polys'][n]; th = np.linspace(0, 2 * math.pi, min(m, 720) + 1) - math.pi / 2
        poly(c, np.stack([cx + r * np.cos(th), cy + r * np.sin(th)], 1), col, 3, glow=0.6 * ST.glow, closed=True)
        lab = text('%s sides' % f'{m:,}', F(MONO, 24), ST.fg); sc = min(1.0, (2 * r - 24) / (lab.shape[1] / SS)); paste(c, lab, cx, cy, sc)
    elif nm == 'darts':
        outline_many(c, [box], ST.muted, 2)
        th = np.linspace(0, math.pi / 2, 60); arc = np.stack([x0 + sz * np.cos(th), y0 + sz - sz * np.sin(th)], 1)
        poly(c, arc, ST.muted, 2)
        k = 20 * n; P = TR['dart_pts'][:k]; I = TR['dart_in'][:k]
        if k:
            xs = (x0 + P[:, 0] * sz).astype(int); ys = (y0 + sz - P[:, 1] * sz).astype(int)
            ci, co = np.array(col, np.float32), np.array(ST.muted, np.float32) * 0.8
            for (xx, yy, ii) in zip(xs[-600:], ys[-600:], I[-600:]): c[max(0, yy - 1):yy + 2, max(0, xx - 1):xx + 2] = ci if ii else co
            for (xx, yy) in zip(xs[-20:], ys[-20:]): circle(c, (xx, yy), 4 + 3 * kick, ST.fg, -1)
    else:
        outline_many(c, [box], mix(ST.bg, ST.muted, 0.5), 1)
        seq = np.array(TR[nm][:n + 1]); lo = max(0, n - 40); seq = seq[lo:]
        ypi = y0 + sz - 10
        # how far from pi, on a log scale: the top is an error of 1, the dashed line 0.0000001
        err = seq - PI; off = np.clip((np.log10(np.abs(err) + 1e-12) + 7) / 7, 0, 1)
        for xx in range(int(x0), int(x0 + sz), 12): c[int(ypi), xx:xx + 6] = np.array(ST.fg, np.float32) * 0.6
        if len(seq) > 1:
            xs = x0 + np.linspace(0, sz, 41)[:len(seq)]; ys = ypi - off * (sz - 24)
            poly(c, np.stack([xs, ys], 1), col, 3, glow=0.5 * ST.glow)
            circle(c, (xs[-1], ys[-1]), 6 + 3 * kick, ST.fg, -1)
        lab = text('π', F(FONT, 26), ST.fg); paste(c, lab, x0 + sz - 12, ypi - 18)


def lane(c, j, nm, kb, kick):
    y0 = LANE_Y0 + j * (LANE_H + GAP)
    c[y0:y0 + LANE_H, 60:W - 60] = c[y0:y0 + LANE_H, 60:W - 60] * 0.4 + np.array(mix(ST.bg, ST.fg, 0.05), np.float32) * 0.6
    n = steps_at(kb); sz = LANE_H - 36
    visual(c, nm, n, 84, y0 + 18, sz, kick)
    tx = 84 + sz + 36
    lab = text(LABEL[nm], F(FONT, 40), ST.fg); paste(c, lab, tx + lab.shape[1] / (2 * SS), y0 + 48)
    digits(c, TR[nm][n], tx, y0 + 118, COL[nm], 58, False)
    s = text('%s %s' % (f'{n * (20 if nm == "darts" else 1):,}', UNIT[nm]), F(MONO, 26), ST.muted); paste(c, s, tx + s.shape[1] / (2 * SS), y0 + 182)
    if FIN[nm] is not None and kb >= FIN[nm]:
        e = float(ease_back((kb - FIN[nm]) / 0.4)); p = PLACE[nm]
        paste(c, text({1: '1st', 2: '2nd'}[p], F(FONT, 84), ST.a if p == 1 else ST.fg, stroke=4), W - 150, y0 + LANE_H / 2 + 20, e * (1 + 0.04 * kick), min(1, e))
        duo_place(c, DUO, p, W - 150, y0 + LANE_H / 2 - 62, 26, e)


def frame(i):
    k = CL.beat(i); kick = float(CL.kick[i]); c = BG.copy()
    if k < TITLE + 0.6:
        a = 1 - float(ease_out((k - TITLE) / 0.5))
        paste(c, text('4 ways to find π', F(FONT, 84), ST.fg), W / 2, 330, 1, a)
        e = float(ease_back((k - Q(1.2, 0.6)) / 0.45))
        paste(c, text('which gets %s first?' % TARGET, F(FONT, 60), ST.a, stroke=4), W / 2, 412, e, a * min(1, e))
    else:
        paste(c, text('first to %s wins' % TARGET, F(FONT, 58), ST.a), W / 2, 360, 1, window(k, TITLE + 0.4, OVER + 0.5))
    for j, nm in enumerate(ORDER): lane(c, j, nm, k, kick)
    if CD <= k < CD + 3.6:
        n = int(k - CD); lab = ['3', '2', '1', 'GO'][min(3, n)]; e = float(ease_back((k - CD - n) / 0.3))
        dim = 0.72 * min(1.0, (k - CD) / 0.25, (CD + 3.6 - k) / 0.35)       # the lanes step back so the count reads cleanly
        c[:] = c * (1 - dim) + BG * dim
        paste(c, text(lab, F(FONT, 240), ST.c if lab == 'GO' else ST.fg, stroke=6), W / 2, 1000, e * (1 + 0.06 * kick), min(1, e) * (1 - float(ease_out((k - CD - n - 0.7) / 0.3))))
    if k >= OVER:
        f = float(ease_out((k - OVER) / 0.8)); c[:] = c * (1 - 0.88 * f) + BG * 0.88 * f
        n = LAST_STEP
        rows = [('Archimedes: %d doublings, %s sides' % (FIRST['archimedes'], f"{TR['polys'][FIRST['archimedes']]:,}"), COL['archimedes'], 46, FONT),
                ('Nilakantha: %d terms' % FIRST['nilakantha'], COL['nilakantha'], 46, FONT),
                ('Leibniz: %.5f after %d terms' % (TR['leibniz'][n], n), COL['leibniz'], 42, FONT),
                ('(it needs about 200,000)', ST.muted, 38, INTER),
                ('darts: %.5f after %s' % (TR['darts'][n], f'{20 * n:,}'), COL['darts'], 42, FONT)]
        for j, (s, col, sz, fnt) in enumerate(rows):
            e = float(ease_back((k - OVER - 0.3 - 0.4 * j) / 0.4)); paste(c, text(s, F(fnt, sz), col, stroke=3 if fnt == FONT and not ST.light else 0), W / 2, 760 + 104 * j, e, min(1, e))
    amp, ph = shake_at(k, HITS, ST)
    o = finish(c, k, amp, ph, 1 + 0.008 * kick, W / 2, H / 2, ST)
    return overlay_fixed(o, ST, k, CL.beats, CREDIT)


if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
