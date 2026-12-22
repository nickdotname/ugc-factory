#!/usr/bin/env python3
"""physics.bounce.lab, style `dominoes`: 2,000 dominoes and one song, counted down to zero (2026-12-21).

    python studio/dominoes_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/dominoes_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

The mechanic is the one the biggest posts in the page's field share (review of 2026-12-21: a large exact number that
holds still for about two seconds, then falls in bursts and must reach zero), the picture is ours: 2,000 dominoes stand
in closed loops that fill the frame round the number. Each loop is let go on a real drum hit of the song, runs both ways
round and meets itself; hits that come close together make the bursts, the gaps between them the rests. The last loop
closes on a bar line and the number is 0. Then they all stand up again in one wave, so the end is the beginning.

Real: the number is a count of the dominoes still standing on that frame; a domino falls as a rod hinged at its foot
until it rests on the next (arena.html solves it), and the run goes round every loop at one speed. Nothing flashes: a
fallen domino shows its lit face and keeps it, so the frame fills with light (never a full-frame flicker).
Knobs: palette (spectrum, heat, ocean; the subject), total."""
import math, os, random, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K

SPEED = 27.0                  # how fast the run goes round a loop, units a second (the frame is about 11 units wide)
INNER, OUTER, LOOPS = (1.75, 1.45, 2.3), (5.55, 9.4, 5.0), 21     # half width, half height, squareness of the first and last loop


def girth(a, b, p):
    t = np.linspace(0, 2 * np.pi, 2000); c, s = np.cos(t), np.sin(t); e = 2 / p
    x, y = np.sign(c) * np.abs(c) ** e * a, np.sign(s) * np.abs(s) ** e * b; return float(np.hypot(np.diff(x), np.diff(y)).sum())


def loops(total):
    """[(a, b, p, dominoes)], outermost first, `total` dominoes in all, evenly spaced over all of them."""
    out = []
    for k in range(LOOPS):
        u = 1 - k / (LOOPS - 1); out.append(tuple(i + (o - i) * u for i, o in zip(INNER, OUTER)))
    g = [girth(*x) for x in out]; n = [int(round(total * v / sum(g))) for v in g]; n[0] += total - sum(n)
    return [(*x, m) for x, m in zip(out, n)], g


def pick_hits(hits, bars, need, first, last):
    """`need` frames to let a loop go on: real hits only, the strongest first, none within 5 frames of another, the last
    beat of every other bar left empty so the bursts are heard as bursts. Too few hits: the strong ones take two loops."""
    free = [(f, s) for f, s in hits if first <= f <= last and not any(a <= f < b for a, b in bars)]; free = free if len(free) >= need // 2 else [(f, s) for f, s in hits if first <= f <= last]
    got = []
    for f, s in sorted(free, key=lambda x: -x[1]):
        if all(abs(f - g) >= 5 for g in got): got.append(f)
        if len(got) == need: break
    if len(got) < 6: return None
    got.sort(); k = 0; base = list(got)
    while len(got) < need: got.append(base[len(base) - 1 - (2 * k) % len(base)]); k += 1
    return sorted(got)


def plan(song_dir, seed, t0):
    import race3d as R
    r = random.Random(seed * 7919 + 5); pal = K.pick('palette', ['spectrum', 'heat', 'ocean'], r); total = int(K.pick('total', ['2000', '1500'], r, weights=[3, 1]))
    c = R.Clock(song_dir, t0, seconds=20.0, intro=4, hold_s=2.6); rings, g = loops(total); n = [x[3] for x in rings]
    run = [v / 2 / SPEED * R.FPS for v in g]                                                    # frames one loop takes, both ways round to the far side
    a = c.a; hits = [(int(round(t * R.FPS)), s + (0.6 if k == 'kick' else 0.3) + 0.5 * (abs(((c.bpos[min(c.n - 1, int(t * R.FPS))] + 0.12) % 4) - 0.12) < 0.12)) for t, k, s in a.get('hit_times', []) if k in ('kick', 'snare')]
    rest = [(c.frame(b), c.frame(b + 1)) for b in range(c.intro + 7, c.land, 8)]
    end = c.end - int(math.ceil(run[-1])) - 1; got = pick_hits(hits, rest, LOOPS - 1, c.go - 2, end - 6)
    if got is None: print('not rendered: too few drum hits here'); raise SystemExit(3)
    f = got + [end]; f[0] = min(f); left = np.full(c.n, total); out = []
    for (ra, rb, p, m), f0, w in zip(rings, f, run):
        s = r.randrange(m); step = w / (m / 2); out.append(dict(a=round(ra, 3), b=round(rb, 3), p=round(p, 3), n=m, f=f0, s=s, w=round(step, 4)))
        for i in range(m):
            q = (i - s) % m; q = min(q, m - q); left[int(math.ceil(f0 + q * step)):] -= 1
    up = c.n - 26; pulse = np.zeros(c.n)
    for x in f:
        for j in range(12):
            if x + j < c.n: pulse[x + j] = max(pulse[x + j], math.exp(-j / 4.0))
    for i in range(up, c.n): left[i] = int(round(total * min(1.0, (i - up) / 20.0)))
    heat = np.cumsum(np.bincount([min(x, c.n - 1) for x in f], minlength=c.n)) / LOOPS
    sp = c.spec(seed, 'neon'); sp.update(mode='domino', rings=out, left=[int(x) for x in left], pulse=[round(float(x), 2) for x in pulse], heat=[round(float(x), 3) for x in heat], up=up, palette=pal, title='%s DOMINOES' % format(total, ','), sub='one song. every hit lets a loop go')
    return sp, c.ts, dict(total=total, hits=f, zero=int(np.argmax(left == 0)), land=c.end)


if __name__ == '__main__':
    import race3d; race3d.cli(plan)
