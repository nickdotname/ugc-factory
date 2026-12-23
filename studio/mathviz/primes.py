"""Algorithm Races: find every prime up to 400, three ways, one operation each on the same clock.
python studio/mathviz/primes.py out.mp4 [--seed N] [--beats 44|24] [--frames a,b,c]

Three lanes, the numbers 2..400 as a 40 x 10 grid in each, every lit cell a real operation of the method named over
it (traces recorded by running them):
  every divisor     for each number, divide by 2, 3, 4 ... until something divides it (14,447 operations)
  up to the root    the same, but stop at the square root (1,561)
  Eratosthenes      walk the numbers; at each one nobody crossed out, cross out its multiples from its square (910)
The tick rate is set so "up to the root" lands on a bar line; the sieve is in first at about half that; "every
divisor" is still in the 100s. Then the numbers: 78 primes, and how many operations each needed. Loops (24 beats).
"""
import sys, os, math, random
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

SLUG, B0, SEED = conf('talk', 32)
ST = Style(SEED)
SHORT = short(); Q = lambda long, brief: brief if SHORT else long
CL = Clock(SLUG, B0, Q(44, 24), loop=SHORT)
TITLE, CD, RACE0, RACE1, OVER = Q(4.0, 2.4), Q(4, 3), Q(8.0, 6.0), Q(28.0, 16.0), Q(31.0, 17.0)
CREDIT = credit(SLUG, SEED)
BG = background(ST); FONT = FONTS[ST.font]
def mix(c1, c2, t): return tuple(int(a * (1 - t) + b * t) for a, b in zip(c1, c2))
N, COLS, ROWS = 400, 40, 10
NAMES = ['naive', 'root', 'sieve']
LABEL = {'naive': 'every divisor', 'root': 'up to the square root', 'sieve': 'sieve of Eratosthenes'}
ORDER = NAMES[:]; random.Random(SEED * 5 + 2).shuffle(ORDER)


def trace(kind):
    """The operations, in order: (number looked at, event) with event 'try' (a division / a look), 'prime', 'comp'."""
    ops = []
    if kind in ('naive', 'root'):
        for n in range(2, N + 1):
            d, comp, k = 2, False, 0
            while (d < n) if kind == 'naive' else (d * d <= n):
                ops.append((n, 'try')); k += 1
                if n % d == 0: comp = True; break
                d += 1
            if not k: ops.append((n, 'try'))                         # 2 (and 3 under the root): one look, nothing to divide by
            ops[-1] = (n, 'comp' if comp else 'prime')
        return ops
    mark = [False] * (N + 1)
    for p in range(2, N + 1):
        ops.append((p, 'comp' if mark[p] else 'prime'))
        if not mark[p] and p * p <= N:
            for m in range(p * p, N + 1, p):
                ops.append((m, 'cross')); mark[m] = True
    return ops


TR = {nm: trace(nm) for nm in NAMES}
PRIMES = [n for n in range(2, N + 1) if all(n % d for d in range(2, int(n ** 0.5) + 1))]
slow = len(TR['root'])
RATE = slow / (RACE1 - RACE0)
FIN = {nm: (RACE0 + len(TR[nm]) / RATE if len(TR[nm]) <= slow else None) for nm in NAMES}
PLACE = {nm: k + 1 for k, nm in enumerate(sorted([n for n in NAMES if FIN[n]], key=lambda n: FIN[n]))}
HITS = {round(FIN[nm] * 2) / 2: 0.7 for nm in NAMES if FIN[nm]}; HITS.update({RACE0: 0.9})
LANE_Y0, LANE_H, GAP = 470, 325, 20
CELL = (W - 160) / COLS
COL = {nm: c for nm, c in zip(NAMES, (ST.c, ST.b, ST.a))}
STATES = {}
DUO = duo_pick(SEED)                          # the duo (studio/duo.py) on the podium: one beside 1st, the other beside 2nd


def state(nm, n):
    """Cell states after n operations: 0 unknown, 1 composite, 2 prime; and the cell being worked on."""
    key = (nm, n)
    if key in STATES: return STATES[key]
    prev = max([m for (k, m) in STATES if k == nm and m <= n] or [0])
    s = STATES[(nm, prev)][0].copy() if prev else np.zeros(N + 1, np.int8)
    cur = None
    for num, ev in TR[nm][prev:n]:
        if ev == 'prime': s[num] = 2
        elif ev in ('comp', 'cross'): s[num] = 1
        cur = num
    if n and cur is None: cur = TR[nm][n - 1][0]
    if len(STATES) > 40: STATES.clear()
    STATES[key] = (s, cur); return s, cur


def lane(c, j, nm, kb, kick):
    y0 = LANE_Y0 + j * (LANE_H + GAP)
    c[y0:y0 + LANE_H, 60:W - 60] = c[y0:y0 + LANE_H, 60:W - 60] * 0.4 + np.array(mix(ST.bg, ST.fg, 0.05), np.float32) * 0.6
    n = 0 if kb < RACE0 else min(len(TR[nm]), int((kb - RACE0) * RATE))
    s, cur = state(nm, n)
    img = np.zeros((ROWS, COLS, 3), np.float32) + np.array(mix(ST.bg, ST.fg, 0.24), np.float32)
    v = s[2:N + 2] if len(s) >= N + 2 else np.concatenate([s[2:], np.zeros(N + 2 - len(s), np.int8)])
    v = v[:ROWS * COLS].reshape(ROWS, COLS)
    img[v == 1] = np.array(mix(ST.bg, ST.fg, 0.07), np.float32)   # crossed out: sunk into the page
    img[v == 2] = np.array(COL[nm], np.float32)
    big = np.kron(img, np.ones((int(CELL), int(CELL), 1), np.float32))
    g = np.ones((int(CELL), int(CELL)), np.float32); g[-3:, :] = 0; g[:, -3:] = 0
    big *= np.tile(g, (ROWS, COLS))[..., None]; big += (1 - np.tile(g, (ROWS, COLS))[..., None]) * np.array(ST.bg, np.float32) * 0.6
    x0 = int((W - COLS * int(CELL)) / 2); my0 = y0 + 60
    c[my0:my0 + big.shape[0], x0:x0 + big.shape[1]] = big
    if cur and n < len(TR[nm]):
        k = cur - 2; cy_, cx_ = divmod(k, COLS)
        circle(c, (x0 + (cx_ + 0.45) * int(CELL), my0 + (cy_ + 0.45) * int(CELL)), int(CELL) * 0.75 + 3 * kick, ST.fg, 3)
    lab = text(LABEL[nm], F(FONT, 40), ST.fg); paste(c, lab, 80 + lab.shape[1] / (2 * SS), y0 + 30)
    sub = '%s operations' % f'{n:,}' if FIN[nm] is None or kb < FIN[nm] else '%s operations' % f'{len(TR[nm]):,}'
    if FIN[nm] is None and cur: sub += ' · at %d' % cur
    s_ = text(sub, F(MONO, 26), ST.muted); paste(c, s_, W - 80 - s_.shape[1] / (2 * SS), y0 + 30)
    if FIN[nm] is not None and kb >= FIN[nm]:
        e = float(ease_back((kb - FIN[nm]) / 0.4)); p = PLACE[nm]
        paste(c, text({1: '1st', 2: '2nd'}[p], F(FONT, 96), ST.a if p == 1 else ST.fg, stroke=5), W - 170, y0 + LANE_H / 2 + 40, e * (1 + 0.04 * kick), min(1, e))
        duo_place(c, DUO, p, W - 335, y0 + LANE_H / 2 + 52, 30, e)


def frame(i):
    k = CL.beat(i); kick = float(CL.kick[i]); c = BG.copy()
    if k < TITLE + 0.6:
        a = 1 - float(ease_out((k - TITLE) / 0.5))
        paste(c, text('find every prime up to 400', F(FONT, 58), ST.fg), W / 2, 320, 1, a)
        e = float(ease_back((k - Q(1.2, 0.6)) / 0.45))
        paste(c, text('which method finishes first?', F(FONT, 58), ST.a, stroke=4), W / 2, 404, e, a * min(1, e))
    else:
        paste(c, text('every prime up to 400', F(FONT, 58), ST.a), W / 2, 360, 1, window(k, TITLE + 0.4, OVER + 0.5))
    for j, nm in enumerate(ORDER): lane(c, j, nm, k, kick)
    if CD <= k < CD + 3.6:
        n = int(k - CD); lab = ['3', '2', '1', 'GO'][min(3, n)]; e = float(ease_back((k - CD - n) / 0.3))
        paste(c, text(lab, F(FONT, 240), ST.c if lab == 'GO' else ST.fg, stroke=6), W / 2, 1000, e * (1 + 0.06 * kick), min(1, e) * (1 - float(ease_out((k - CD - n - 0.7) / 0.3))))
    if k >= OVER:
        f = float(ease_out((k - OVER) / 0.8)); c[:] = c * (1 - 0.88 * f) + BG * 0.88 * f
        rows = [('%d primes up to 400' % len(PRIMES), ST.fg, 60, FONT),
                ('sieve: %s operations' % f"{len(TR['sieve']):,}", COL['sieve'], 50, FONT),
                ('square root: %s' % f"{len(TR['root']):,}", COL['root'], 50, FONT),
                ('every divisor: %s' % f"{len(TR['naive']):,}", COL['naive'], 50, FONT),
                ('the sieve is 2,300 years old', ST.muted, 40, INTER)]
        for j, (s, col, sz, fnt) in enumerate(rows):
            e = float(ease_back((k - OVER - 0.3 - 0.4 * j) / 0.4)); paste(c, text(s, F(fnt, sz), col, stroke=3 if fnt == FONT and not ST.light else 0), W / 2, 760 + 104 * j, e, min(1, e))
    amp, ph = shake_at(k, HITS, ST)
    o = finish(c, k, amp, ph, 1 + 0.008 * kick, W / 2, H / 2, ST)
    return overlay_fixed(o, ST, k, CL.beats, CREDIT)


if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
