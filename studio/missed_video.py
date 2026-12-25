#!/usr/bin/env python3
"""8bit.tests, style `missed`: a shell game you can win, and the thing in the middle of it that you did not see.

    python studio/missed_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/missed_video.py SONG_DIR SEED SHEET.png --frames 0,60,200        or  OUT.wav --sound
    CQ_KNOBS='{"act":"sofa"}' forces a knob.

DON'T LOSE THE CHERRY: a treat goes under one of three to five containers, which swap places on the song's beats, faster through four
levels. Meanwhile two of ours (red hat, blue hat) do something absurd right behind them, and the room turns into somewhere else.
WHERE IS IT? holds on the numbers and is never answered. Then the replay, the game dimmed and the thing ringed, one short line each.
The room turning back is the way into frame 0.

The game is honest: `shuffle` moves the containers, `where` reads their places, nothing is swapped out of sight, nobody walks in front of
them, and the true answer is in the plan (never on screen or in a caption). It is the old experiment on what attention leaves out
(Simons and Chabris, 1999): no numbers from it are quoted.

`miss: drums` is the same game with nothing to see: the song's drums are gone for four bars (levels 3 and 4) and the replay plays that
stretch again. Its sound in those bars is the song's other three stems; everywhere else it is the master, untouched.

Knobs: miss (stage, drums), act (the subject), holder, treat, change, count (3-5)."""
import json, math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
from kickgame_video import FPS, W, H, _jload, text_pil

WHITE, INK, CREAM, GOLD, RED, BLUE, SKIN = (255, 255, 255), (18, 12, 28), (255, 246, 220), (255, 214, 64), (226, 48, 60), (64, 120, 236), (246, 196, 156)
TREATS = {'cherry': 'CHERRY', 'donut': 'DONUT', 'cheese': 'CHEESE', 'fish': 'FISH'}
HOLDERS = ('cups', 'hats', 'turtles')
ACTS = {'sofa': ('THEY MOVED', 'A SOFA'), 'duck': ('SOMEONE RODE', 'A DUCK'), 'chicken': ('A CHICKEN', 'DANCED'), 'canoe': ('THEY PADDLED', 'A CANOE')}
CHANGES = {'kitchen-beach': ('THIS WAS', 'A KITCHEN'), 'meadow-snow': ('IT WAS', 'SUMMER'), 'beach-moon': ('THIS WAS', 'A BEACH'), 'kitchen-sea': ('THIS WAS', 'A KITCHEN'), 'meadow-beach': ('THIS WAS', 'A MEADOW')}
Y0, FLOOR, BASE = 130, 312, 356                     # the moving part's top row, where people walk, where containers stand


# ------------------------------------------------------------ the game
def shuffle(n, g, per, r):
    """[(first beat, last beat, {from place: to place}, level)] from beat 0, `per` beats a level; every swap ends on a beat, or on a half
    beat in level 4 where that still leaves a quarter of a second. Level 1 one slow swap at a time, 2 one a beat, 3 two pairs at once
    (three containers: all three change), 4 the quickest: neighbours only."""
    out = []; b = 0
    for lv in range(1, 5):
        step = 2 if lv == 1 else .5 if lv == 4 and g >= .48 else 1; end = lv * per; last = None
        while b < end - 1e-6:
            for _ in range(50):
                p = list(range(n)); r.shuffle(p)
                if lv <= 2: m = {p[0]: p[1], p[1]: p[0]}
                elif lv == 4 and step == .5: a = r.randrange(n - 1); m = {a: a + 1, a + 1: a}
                elif n == 3 or (n == 5 and r.random() < .3): a = r.randrange(n - 2); q = [a, a + 1, a + 2] if r.random() < .5 else [a + 2, a + 1, a]; m = {q[0]: q[1], q[1]: q[2], q[2]: q[0]}      # neighbours, so that they pass well apart
                else: q = sorted(r.sample(range(n), 4)); m = {q[0]: q[1], q[1]: q[0], q[2]: q[3], q[3]: q[2]}      # side by side, never through each other
                if m != last: break
            last = m; out.append((b, b + step, m, lv)); b += step
    return out


def where(moves, place, upto=1e9):
    """The place a container that starts at `place` stands in after every move that has ended by beat `upto`."""
    for _a, e, m, _l in moves:
        if e <= upto + 1e-6: place = m.get(place, place)
    return place


def game(n, g, per, seed):
    """A shuffle worth following: the treat is moved by at least half of the swaps, stands in three places or more, and ends elsewhere."""
    r = random.Random(seed * 977 + 5)
    for _ in range(4000):
        mv = shuffle(n, g, per, r); s = r.randrange(n); p = s; seen = {s}; hit = 0; late = 0
        for a, e, m, l in mv: hit += p in m; late += l == 4 and p in m; p = m.get(p, p); seen.add(p)
        if hit >= .5 * len(mv) and late >= 2 and len(seen) >= min(n, 4) and p != s: return mv, s
    raise RuntimeError('no game')


def beats(g):
    """Beats of: the start, one level, the question, the replay, the way back. 27 to 35 s in all, whole bars."""
    ev = lambda s, q=2: max(q, int(round(s / g / q)) * q)
    a, l, w, rp, tail = ev(2.1), ev(3.9), ev(4.2), ev(6.4), ev(4.2); return a, l, w, rp, tail + (-(a + 4 * l + w + rp + tail)) % 4


# ------------------------------------------------------------ small pixel tools
def ell(c, x, y, rx, ry, col, **k):
    import numpy as np
    from pix8 import solid
    yy, xx = np.ogrid[0:c.shape[0], 0:c.shape[1]]; m = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 <= 1; solid(c, m, col, **k); return m


def poly(c, pts, col, **k):
    from pix8 import solid, poly_mask
    m = poly_mask(pts, c.shape[0], c.shape[1]); solid(c, m, col, **k); return m


def box(c, x0, y0, x1, y1, col): c[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = col


def slab(c, x0, y0, x1, y1, col, **k): return poly(c, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, **k)


def line(c, pts, col, w=1):
    import cv2, numpy as np
    m = np.zeros(c.shape[:2], np.uint8); cv2.polylines(m, [np.round(np.asarray(pts, float)).astype(np.int32)], False, 1, w); c[m > 0] = col


def limb(c, pts, col, w): line(c, pts, INK, w + 3); line(c, pts, col, w)


class Sprite:
    def __init__(self, w, h, draw):
        import numpy as np
        c = np.full((h, w, 3), -1, np.float32); draw(c); self.m = c[..., 0] >= 0; self.c = c; self.w, self.h = w, h

    def put(self, c, x, y, k=1.):
        x, y = int(round(x)), int(round(y)); x0, y0 = max(0, x), max(0, y); x1, y1 = min(c.shape[1], x + self.w), min(c.shape[0], y + self.h)
        if x1 <= x0 or y1 <= y0: return
        s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x)); m = self.m[s]; c[y0:y1, x0:x1][m] = self.c[s][m] * k


def treat(c, k, x, y):
    """A treat about 22 px wide, standing on (x, y)."""
    if k == 'cherry': line(c, [(x - 6, y - 8), (x, y - 22), (x + 7, y - 8)], (70, 140, 70), 2); poly(c, [(x, y - 22), (x + 10, y - 26), (x + 11, y - 19)], (96, 190, 84)); [ell(c, x + d, y - 6, 7, 7, (236, 44, 72), hi=(255, 170, 180)) for d in (-7, 7)]
    elif k == 'donut': ell(c, x, y - 9, 13, 10, (222, 150, 84)); ell(c, x, y - 11, 12, 8, (255, 130, 180), ink=None); ell(c, x, y - 10, 4, 3, (120, 60, 50)); [box(c, x + a, y + b, x + a + 2, y + b + 1, q) for a, b, q in ((-8, -13, GOLD), (-2, -17, WHITE), (6, -14, BLUE), (7, -8, GOLD), (-6, -6, WHITE))]
    elif k == 'cheese': poly(c, [(x - 13, y - 9), (x + 9, y - 21), (x + 13, y - 9), (x + 13, y), (x - 13, y)], (255, 206, 70)); [ell(c, x + a, y + b, q, q, (222, 150, 40), ink=None, rim=False) for a, b, q in ((-5, -4, 2.4), (5, -6, 3), (6, -14, 2))]
    else: poly(c, [(x + 6, y - 9), (x + 15, y - 17), (x + 15, y - 1)], (70, 170, 210)); ell(c, x - 2, y - 9, 12, 8, (90, 200, 230)); box(c, x - 9, y - 12, x - 6, y - 9, INK)


def holder(c, k, w, h):
    """One container, w wide, standing on the bottom of its canvas. All of them alike: nothing tells them apart."""
    x = c.shape[1] // 2; y = c.shape[0] - 3; q = w / 2
    if k == 'cups':
        poly(c, [(x - q * .72, y - h), (x + q * .72, y - h), (x + q, y), (x - q, y)], (232, 66, 78), hi=(255, 150, 140)); poly(c, [(x - q * .84, y - h * .55), (x + q * .84, y - h * .55), (x + q * .91, y - h * .3), (x - q * .91, y - h * .3)], CREAM, ink=None, rim=False); slab(c, x - q, y - 5, x + q, y, (250, 196, 80)); slab(c, x - q * .72, y - h, x + q * .72, y - h + 3, (250, 150, 130), ink=None, rim=False)
    elif k == 'hats': slab(c, x - q * .7, y - h, x + q * .7, y - 4, (74, 66, 112), hi=(140, 130, 190)); box(c, x - q * .7 + 1, y - 14, x + q * .7, y - 7, (250, 100, 120)); ell(c, x, y - 4, q, 5, (74, 66, 112), hi=(140, 130, 190))
    else:
        for d in (-1, 1): ell(c, x + d * q * .62, y - 3, 7, 5, (150, 206, 104))
        m = ell(c, x, y - 6, q, h - 8, (56, 150, 110), hi=(140, 220, 150)); c[y - 6:, :][m[y - 6:, :]] = (240, 214, 140)
        for a, b in ((-.45, .5), (.45, .5), (0, .82), (0, .32)): ell(c, x + a * q, y - 6 - b * (h - 8), q * .2, h * .11, (36, 110, 92), ink=None, rim=False)


# ------------------------------------------------------------ the places
def place(k, seed):
    """A whole background, 270 x 480: what is behind the counter and what is in front of it."""
    import numpy as np
    from pix8 import ramp, BY, fbm
    r = random.Random(seed * 7 + len(k)); c = np.zeros((480, 270, 3), np.float32); yy, xx = np.mgrid[0:480, 0:270]; by = BY[:, :270]
    sky = lambda pal, y1=300: ramp(np.clip(yy / y1, 0, 1), pal, by); tex = fbm(480, 270, seed + 9, cells=(20, 10, 5, 3))
    def hills(y, a, col, sd, cell=60):
        h = fbm(1, 270, seed + sd, cells=(cell, cell // 2, 8))[0]; m = yy >= (y - a * h)[None, :]; c[m] = col; c[m & ~np.roll(m, 1, 0)] = np.minimum(255, np.array(col) * 1.25 + 14); c[m & (tex > .62 + .3 * by)] = np.array(col) * .88
    def floor(pal): f = yy >= FLOOR - 22; c[f] = ramp(.15 + .8 * tex, pal, by)[f]
    def cloud(x, y, s, col): [ell(c, x + a * s, y + b * s, q * s, q * .6 * s, col, ink=None, rim=False) for a, b, q in ((-13, 2, 11), (0, -3, 14), (14, 2, 10))]
    if k == 'kitchen':
        c[:] = (120, 196, 190)
        for y in range(0, 300, 18): c[y] = (92, 164, 166)
        for x in range(0, 270, 18): c[:300, x] = (92, 164, 166)
        for y in range(0, 300, 36):
            for x in range(0, 270, 36): c[y + 1:y + 18, x + 1:x + 18] = (142, 214, 204)
        slab(c, 88, 140, 182, 226, (250, 240, 220)); box(c, 94, 146, 176, 220, (150, 214, 250)); cloud(120, 172, .8, WHITE); box(c, 94, 204, 176, 220, (110, 190, 100)); box(c, 133, 146, 137, 220, (250, 240, 220)); box(c, 94, 180, 176, 184, (250, 240, 220))
        for d in (0, 1): poly(c, [(84 + d * 102, 136), (104 + d * 62, 136), (96 + d * 78, 190), (84 + d * 102, 196)], (240, 96, 96))
        for x0 in (6, 200):                                                           # shelves of jars, a pan rail
            slab(c, x0, 196, x0 + 64, 202, (150, 92, 66)); [(slab(c, x0 + 4 + j * 15, 180 - (j % 2) * 4, x0 + 15 + j * 15, 195, q), box(c, x0 + 5 + j * 15, 177 - (j % 2) * 4, x0 + 15 + j * 15, 180 - (j % 2) * 4, (90, 60, 60))) for j, q in enumerate(((250, 196, 80), (232, 90, 90), (120, 180, 90), (180, 120, 210)))]
        slab(c, 214, 232, 262, 300, (238, 238, 244)); box(c, 218, 258, 258, 260, (150, 150, 170)); box(c, 252, 240, 255, 254, (120, 120, 140)); slab(c, 6, 240, 60, 300, (232, 120, 90)); box(c, 12, 256, 54, 288, (70, 40, 50)); ell(c, 33, 274, 14, 9, (255, 180, 70), ink=None)
        f = yy >= FLOOR - 22; ck = ((xx // 22 + (yy - 290) // 14) % 2) == 0; c[f] = (246, 226, 196); c[f & ck] = (206, 120, 100)
    elif k == 'beach':
        c[:] = sky([(70, 170, 240), (120, 206, 250), (190, 234, 250), (255, 240, 200)], 240); ell(c, 206, 160, 20, 20, (255, 236, 130), ink=None); cloud(60, 154, 1.2, WHITE); cloud(236, 196, .8, WHITE); s = (yy >= 226) & (yy < 300); c[s] = ramp((yy - 226) / 74, [(40, 130, 200), (60, 180, 214), (130, 226, 220)], by)[s]
        for _ in range(50): x, y, n = r.randrange(270), r.randrange(230, 288), r.randrange(6, 20); c[y, x:x + n] = (220, 250, 250)
        poly(c, [(108, 226), (150, 226), (142, 236), (116, 236)], (200, 80, 70)); poly(c, [(130, 222), (130, 190), (152, 222)], WHITE)
        floor([(226, 180, 110), (246, 208, 136), (255, 230, 170)])
        for bx, d in ((20, 1), (252, -1)):
            line(c, [(bx, 300), (bx + d * 6, 250), (bx + d * 2, 196)], INK, 11); line(c, [(bx, 300), (bx + d * 6, 250), (bx + d * 2, 196)], (150, 100, 66), 7); [poly(c, [(bx + d * 2, 194), (bx + 26 * math.cos(a), 184 + 22 * math.sin(a) - 8), (bx + 46 * math.cos(a), 200 + 30 * math.sin(a))], (60, 160, 90)) for a in (-2.6, -1.9, -.6, .1, 2.8)]
    elif k == 'meadow':
        c[:] = sky([(90, 180, 245), (150, 214, 250), (220, 240, 230)], 260); ell(c, 60, 156, 18, 18, (255, 232, 120), ink=None); cloud(130, 166, 1.1, WHITE); cloud(220, 150, 1, WHITE); hills(262, 50, (120, 190, 130), 1); hills(284, 36, (92, 170, 96), 2, 40); floor([(60, 140, 70), (90, 176, 80), (140, 206, 90)])
        for x in (22, 246): slab(c, x - 6, 240, x + 6, 300, (130, 84, 60)); [ell(c, x + a, 222 + b, 24, 21, (70, 160, 86)) for a, b in ((-14, 8), (14, 8), (0, -12))]
        for _ in range(40): x, y = r.randrange(268), r.choice((r.randrange(294, 312), r.randrange(396, 476))); q = r.choice((WHITE, (255, 150, 180), GOLD)); box(c, x, y, x + 3, y + 1, q); box(c, x + 1, y - 1, x + 2, y + 2, q)
    elif k == 'snow':
        c[:] = sky([(16, 22, 70), (30, 48, 110), (70, 90, 160), (130, 130, 190)], 280)
        for _ in range(90): c[r.randrange(4, 220), r.randrange(270)] = (250, 250, 230)
        ell(c, 206, 158, 16, 16, (250, 244, 214), ink=None); hills(262, 50, (120, 140, 200), 1); hills(284, 36, (180, 200, 236), 2, 40); floor([(170, 190, 232), (210, 224, 248), (244, 250, 255)])
        for x in (22, 246):
            for j in range(3): poly(c, [(x, 190 + j * 26), (x - 20 - j * 5, 226 + j * 27), (x + 20 + j * 5, 226 + j * 27)], (40, 90, 100)); poly(c, [(x, 190 + j * 26), (x - 9, 206 + j * 26), (x + 9, 206 + j * 26)], (240, 246, 255), ink=None)
        slab(c, 92, 240, 142, 290, (150, 86, 70)); poly(c, [(84, 242), (117, 212), (150, 242)], (240, 246, 255)); box(c, 100, 254, 114, 268, (255, 214, 110)); box(c, 122, 256, 134, 290, (90, 50, 50))
    elif k == 'sea':
        c[:] = sky([(20, 90, 170), (20, 110, 180), (24, 80, 150), (20, 50, 110)], 300)
        for j in range(5): m = np.abs(xx - (30 + j * 55) + (yy - 150) * .3) < 9 + yy * .03; c[m & (by > .7) & (yy < 290)] += (30, 50, 50)
        hills(284, 60, (24, 70, 120), 1, 40); floor([(190, 160, 120), (216, 190, 140), (236, 216, 170)])
        for x, q in ((14, (240, 90, 120)), (34, (250, 150, 90)), (238, (200, 110, 230)), (258, (240, 90, 120))): [limb(c, [(x, 304), (x + a * .5, 270), (x + a, 238 + abs(a))], q, 5) for a in (-12, 0, 12)]
        for _ in range(9): x, y, d = r.randrange(20, 250), r.randrange(150, 236), r.choice((-1, 1)); q = r.choice((GOLD, (255, 130, 90), (150, 230, 220))); poly(c, [(x - d * 5, y), (x - d * 12, y - 5), (x - d * 12, y + 5)], q); ell(c, x, y, 7, 5, q); box(c, x + d * 3, y - 2, x + d * 3 + 2, y, INK)
    else:
        c[:] = sky([(8, 6, 24), (18, 12, 44), (34, 22, 70)], 300)
        for _ in range(150): c[r.randrange(4, 270), r.randrange(270)] = r.choice(((250, 250, 230), (150, 150, 210)))
        m = ell(c, 190, 176, 30, 30, (60, 130, 220)); c[m & (tex > .52)] = (90, 190, 110); c[m & (tex < .28)] = WHITE; hills(280, 40, (112, 112, 140), 1); floor([(120, 120, 146), (156, 156, 180), (196, 196, 214)])
        for _ in range(12): x, y, q = r.randrange(270), r.choice((r.randrange(298, 312), r.randrange(400, 474))), r.randrange(6, 16); ell(c, x, y, q, q * .3, (110, 110, 136), hi=(90, 90, 116), lo=(210, 210, 226), ink=None)
        poly(c, [(40, 292), (46, 250), (64, 250), (70, 292)], (220, 220, 232)); ell(c, 55, 244, 14, 14, (220, 220, 232)); ell(c, 55, 243, 6, 6, (90, 200, 230)); [line(c, [(55 + d * 12, 276), (55 + d * 24, 296)], (240, 190, 80), 3) for d in (-1, 1)]
    return c


# ------------------------------------------------------------ who walks through. y counts from Y0; (x, y) is between the feet
def person(c, x, y, who, step=0., arms=(0., 0.), sit=False, face=1, legs=True):
    """One of ours, about 92 px tall. arms: how high each goes, -1 down to 1 up."""
    top, hat, ht = ((250, 250, 250), RED, WHITE) if who == 'red' else ((255, 168, 64), BLUE, GOLD); jean = (60, 84, 150) if who == 'red' else (70, 120, 86); hip = y - 32 + (8 if sit else 0); bob = 0 if sit else -2 * abs(math.sin(step))
    if legs:
        for d in (-1, 1):
            s = math.sin(step) * d
            if sit: limb(c, [(x + d * 6, hip), (x + d * 9, hip + 12), (x + d * 9, y)], jean, 8); f = (x + d * 9, y)
            else: f = (x + d * 4 + 12 * s, y - 7 * max(0, math.cos(step) * d)); limb(c, [(x + d * 4, hip + bob), (x + d * 4 + 6 * s + face * 2, (hip + f[1]) / 2), f], jean, 8)
            slab(c, f[0] - 5 + face, f[1] - 4, f[0] + 7 + face, f[1] + 2, (240, 240, 250) if who == 'red' else (200, 60, 70))
    y0 = hip + bob
    for d, a in zip((-1, 1), arms): h = (x + d * (17 + 6 * (1 - abs(a))), y0 - 20 - 24 * a); limb(c, [(x + d * 10, y0 - 25), (x + d * 19, y0 - 20 - 10 * a), h], top, 7); ell(c, h[0], h[1], 4.5, 4.5, SKIN)
    slab(c, x - 12, y0 - 30, x + 12, y0 + 3, top)
    if who == 'red': [box(c, x - 11, y0 - 26 + q, x + 12, y0 - 23 + q, (80, 170, 200)) for q in (0, 8, 16)]
    else: box(c, x - 6, y0 - 12, x + 7, y0 - 4, (226, 130, 40))
    hy = y0 - 44; ell(c, x, hy, 14, 14, SKIN, hi=(255, 224, 190)); [box(c, x + face * 3 + d * 5 - 1, hy - 1, x + face * 3 + d * 5 + 2, hy + 4, INK) for d in (-1, 1)]; line(c, [(x + face * 3 - 4, hy + 7), (x + face * 3, hy + 9), (x + face * 3 + 4, hy + 7)], INK, 2)
    if who == 'red': poly(c, [(x - 14, hy - 6), (x - 8, hy - 21), (x + 3, hy - 25), (x + 14, hy - 6)], hat); limb(c, [(x + 2, hy - 23), (x - face * 13, hy - 17), (x - face * 18, hy - 7)], hat, 5); ell(c, x - face * 18, hy - 4, 5, 5, WHITE)
    else: poly(c, [(x - 14, hy - 6), (x - 2, hy - 34), (x + 14, hy - 6)], hat); ell(c, x - 2, hy - 34, 4, 4, ht); [poly(c, [(x + d * 13, hy - 1), (x + d * 24, hy - 9), (x + d * 13, hy + 6)], SKIN) for d in (-1, 1)]
    slab(c, x - 16, hy - 9, x + 16, hy - 3, ht)


def act(c, k, u, b):
    """What goes on behind the containers, u from 0 (off the left) to 1 (off the right), b the song's beat. Stops in the middle on purpose."""
    y = FLOOR - Y0; ease = lambda q: q * q * (3 - 2 * q); mid = .34 <= u <= .68
    x = -80 + 215 * ease(u / .34) if u < .34 else 135 if mid else 135 + 215 * ease((u - .68) / .32); st = 0 if mid else b * math.pi; hop = abs(math.sin(b * math.pi))
    if k == 'sofa':
        up = 0 if mid else 16; sofa = lambda: (slab(c, x - 48, y - 52 - up, x + 48, y - 20 - up, (210, 80, 130)), [slab(c, x + d * 40 - 9, y - 40 - up, x + d * 40 + 9, y - 6 - up, (236, 110, 156)) for d in (-1, 1)], slab(c, x - 32, y - 28 - up, x + 32, y - 6 - up, (240, 130, 170)), [slab(c, x + d * 36 - 3, y - 6 - up, x + d * 36 + 3, y + 1 - up, (120, 76, 60)) for d in (-1, 1)])
        if mid: sofa(); person(c, x - 17, y - 2, 'red', arms=(.9 if hop > .5 else .3, -.3), sit=True); person(c, x + 18, y - 2, 'blue', arms=(-.3, .9 if hop <= .5 else .3), sit=True, face=-1)
        else: person(c, x - 62, y, 'red', st, (-.2, 0)); person(c, x + 62, y, 'blue', st + 1.5, (0, -.2)); sofa()
    elif k == 'duck':
        dy = 5 * hop; Y = (255, 214, 60); person(c, x - 6, y - 34 - dy, 'red', arms=(.9, .3 + .6 * hop), sit=True, legs=False); poly(c, [(x - 62, y - 48 - dy), (x - 40, y - 34 - dy), (x - 40, y - 14 - dy)], Y); ell(c, x, y - 22 - dy, 52, 25, Y, hi=(255, 246, 170), lo=(230, 150, 40)); ell(c, x + 38, y - 60 - dy, 23, 22, Y, hi=(255, 246, 170), lo=(230, 150, 40)); poly(c, [(x + 56, y - 62 - dy), (x + 78, y - 56 - dy), (x + 56, y - 49 - dy)], (250, 120, 50)); box(c, x + 44, y - 68 - dy, x + 49, y - 61 - dy, INK); box(c, x + 44, y - 68 - dy, x + 46, y - 66 - dy, WHITE); ell(c, x - 10, y - 24 - dy, 24, 13, (250, 190, 40)); [slab(c, x + d * 28 - 7, y - 3, x + d * 28 + 7, y + 3, (90, 90, 120)) for d in (-1, 1)]
    elif k == 'chicken':
        s = 1 if int(b) % 2 else -1; q = 4 * s if mid else 0; dy = 9 * hop; [limb(c, [(x + d * 11, y - 28 - dy), (x + d * 13, y - 12), (x + d * 13 + (6 * s if mid else 9 * math.sin(st) * d), y - 1)], (250, 150, 50), 4) for d in (-1, 1)]; [poly(c, [(x + d * 26, y - 62 - dy), (x + d * 56, y - (90 if d == s else 46) - dy), (x + d * 30, y - 34 - dy)], (236, 236, 244)) for d in (-1, 1)]
        ell(c, x, y - 46 - dy, 34, 30, WHITE, lo=(206, 206, 224)); ell(c, x + q, y - 86 - dy, 19, 22, WHITE, lo=(206, 206, 224)); [ell(c, x + q + a, y - 109 - dy + abs(a) * .3, 6, 7, RED) for a in (-9, 9, 0)]; poly(c, [(x + q - 8, y - 85 - dy), (x + q + 8, y - 85 - dy), (x + q, y - 74 - dy)], (250, 150, 50)); [(ell(c, x + q + d * 9, y - 92 - dy, 4, 5, WHITE), box(c, x + q + d * 9 - 1, y - 94 - dy, x + q + d * 9 + 2, y - 90 - dy, INK)) for d in (-1, 1)]; ell(c, x + q, y - 68 - dy, 5, 7, RED)
        for d, w in ((-1, 'red'), (1, 'blue')): person(c, x + d * 72, y, w, st if not mid else b * math.pi, (.9, .9) if (int(b) % 2 == (d > 0)) else (.1, .1), face=-d if mid else 1)
    else:
        sw = math.sin(b * math.pi)
        for d, w in ((-1, 'blue'), (1, 'red')): person(c, x + d * 34, y - 6, w, arms=(.2 + .4 * sw, .5 - .4 * sw), sit=True, legs=False)
        poly(c, [(x - 90, y - 44), (x - 66, y - 30), (x + 66, y - 30), (x + 90, y - 44), (x + 74, y - 8), (x + 56, y), (x - 56, y), (x - 74, y - 8)], (190, 84, 60), hi=(250, 170, 110)); poly(c, [(x - 80, y - 24), (x + 80, y - 24), (x + 76, y - 16), (x - 76, y - 16)], CREAM, ink=None, rim=False)
        for d in (-1, 1): a = (x + d * 34 + 6 - 14 * sw, y - 66); e = (x + d * 34 + 20 + 16 * sw, y - 4); limb(c, [a, e], (222, 170, 96), 3); ell(c, e[0], e[1], 6, 9, (222, 170, 96))
    return x


# ------------------------------------------------------------ the video
class Video:
    def __init__(self, song_dir, seed, t0):
        import numpy as np, soundfile as sf, beat as A
        self.np = np; r = random.Random(seed * 7919 + 17); self.seed = seed; self.dir = song_dir; self.song = song = _jload(os.path.join(song_dir, 'song.json')); self.slug = os.path.basename(os.path.normpath(song_dir)); self.master = os.path.join(song_dir, 'master.ogg')
        self.act = K.pick('act', list(ACTS), r); self.change = K.pick('change', list(CHANGES), r); self.hold = K.pick('holder', list(HOLDERS), r); self.treat = K.pick('treat', list(TREATS), r); self.count = int(K.pick('count', ['4', '5', '3'], r)); self.miss = K.pick('miss', ['stage', 'drums'], r)
        end = sf.info(self.master).duration; g = self.g = 60 / song['tempo']; a, l, w, rp, tail = beats(g); self.S, self.Q, self.R, self.Z, self.N = a, a + 4 * l, a + 4 * l + w, a + 4 * l + w + rp, a + 4 * l + w + rp + tail; self.per = l
        b0 = 4 * math.ceil(A.beat_of_time(song, t0) / 4 - 1e-6)
        while b0 > 0 and A.time_of_beat(song, b0 + self.N) > end - .2: b0 -= 4
        if A.time_of_beat(song, b0 + self.N) > end: print('not rendered: the song is too short'); sys.exit(3)
        self.t0 = A.time_of_beat(song, b0); self.T = self.N * g; self.t1 = self.t0 + self.T; self.n = int(round(self.T * FPS)); self.moves, self.start = game(self.count, g, l, seed); self.answer = where(self.moves, self.start)
        self.gap = (a + 2 * l, a + 4 * l)                                            # the drums variant: levels 3 and 4
        self.a0, self.a1 = a + 1.4 * l, a + 3.95 * l                                 # when they come and go
        if self.miss == 'drums': self.check_drums()
        ka, kb = self.change.split('-'); self.A, self.B = place(ka, seed), place(kb, seed)
        sp = min(66, 252 // self.count); self.xs = [135 + sp * (j - (self.count - 1) / 2) for j in range(self.count)]; self.w = {3: 56, 4: 50, 5: 42}[self.count]; self.h = 44; self.sp = Sprite(self.w + 8, self.h + 8, lambda c: holder(c, self.hold, self.w, self.h)); self.tr = Sprite(36, 34, lambda c: treat(c, self.treat, 18, 31))
        self.credit_sp = text_pil('\u266a %s \u2014 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters')), 30)

    # ---- where things are, at beat b of the video
    def places(self, b):
        """{container: (x, y, how near)} at beat b; container j starts at place j."""
        q = b - self.S; out = {}
        for j in range(self.count):
            p = j; x, y, z = None, 0, 0
            for s, e, m, _l in self.moves:
                if q >= e: p = m.get(p, p); continue
                if q > s and p in m:
                    u = min(1., (q - s) / ((e - s) * .92)); u = u * u * (3 - 2 * u); d = m[p] - p; k = max(0., math.sin(math.pi * u)) ** .6; x = self.xs[p] + (self.xs[m[p]] - self.xs[p]) * u; z = 1 if d > 0 else -1; y = z * k * (19 if z > 0 else 25)
                break
            out[j] = (self.xs[p] if x is None else x, y, z)
        return out

    def lift(self, b): return 1. if b < self.S - 1.3 else max(0., 1 - (b - self.S + 1.3) / .9)

    def mix(self, b):
        """How far the room has turned into the other one."""
        return 0. if self.miss == 'drums' else max(0., min(1., (b - self.S - .4 * self.per) / (3.4 * self.per)))

    def small(self, i):
        from pix8 import title, BY
        np = self.np; t = i / FPS; b = t / self.g; rep = self.R <= b < self.Z; back = b >= self.Z; vb = b                          # vb: the beat of the game being shown
        if rep: q = (b - self.R) / (self.Z - self.R); vb = self.gap[0] - 4 + (b - self.R) if self.miss == 'drums' else self.a0 + (self.a1 - self.a0) * min(1, max(0, .12 + .88 * q))
        k = self.mix(vb)
        if back: k = self.mix(self.Q) * max(0., 1 - (b - self.Z) / 2.4)                # the room turns back
        if 0 < k < 1: e = np.clip((k * 330 - np.arange(270)) / 60, 0, 1); e = (e if self.seed % 2 else e[::-1])[None, :, None]; c = self.A * (1 - e) + self.B * e      # a wide soft edge that creeps across
        else: c = (self.A if k <= 0 else self.B).copy()
        v = c[Y0:]; ax = None
        if self.miss == 'stage' and self.a0 < vb < self.a1 and not back: ax = act(v, self.act, (vb - self.a0) / (self.a1 - self.a0), vb)
        if self.miss == 'drums': self.kit(v, vb)
        slab(c, -4, 334, 274, 372, (166, 104, 78), hi=(230, 170, 120)); slab(c, -4, 366, 274, 400, (122, 70, 66)); [box(c, x, 368, x + 1, 399, (90, 48, 54)) for x in range(18, 270, 39)]      # the counter
        for x, y, z in ((16 + j * 34, 420 + 18 * (j % 2), j) for j in range(8)):       # a row of birds, who look at what you should have looked at
            y -= 3 * abs(math.sin(math.pi * b)) * (int(b) % 2 == z % 2); q = ((250, 196, 80), (240, 110, 110), (120, 200, 230), (150, 210, 110))[z % 4]; w = c[int(y) - 22:int(y) + 22, max(0, x - 18):x + 18]; cx = min(x, 18); ell(w, cx, 24, 14, 14, q); poly(w, [(cx - 4, 26), (cx + 4, 26), (cx, 31)], (250, 140, 60)); e = 0 if ax is None else max(-2, min(2, (ax - x) / 30)); [(ell(w, cx + d * 5, 19, 4, 4, WHITE, ink=None, rim=False), box(w, cx + d * 5 + e - 1, 17 - (ax is not None), cx + d * 5 + e + 1, 20 - (ax is not None), INK)) for d in (-1, 1)]
        dim = rep or back; layer = c.copy() if dim else c; lift = 0. if dim or b >= self.S else self.lift(b); P = self.places(0 if back else vb)
        for j, (x, y, z) in sorted(P.items(), key=lambda q: q[1][1]):
            m = layer[int(BASE + y) - 2:int(BASE + y) + 3, max(0, int(x - self.w * .5)):int(x + self.w * .5)]; m *= .55
            if j == self.start and lift > 0: self.tr.put(layer, x - 18, BASE - 32)
            self.sp.put(layer, x - self.sp.w / 2, BASE + y - self.sp.h + 3 - (44 * lift if j == self.start else 0))
        if dim: c[:] = np.where(np.abs(layer - c).sum(2, keepdims=True) > 1, c * .55 + layer * .14, c)
        T = TREATS[self.treat]; word = lambda a_, b_, top=GOLD: (title(c, a_, 135, 56, 3, WHITE, (206, 200, 255)), title(c, b_, 135, 84, 5 if len(b_) <= 8 else 4 if len(b_) <= 11 else 3, WHITE, top)); lv = min(4, 1 + max(0, int((b - self.S) / self.per)))
        if b < self.Q:
            word('DON\'T LOSE', 'THE ' + T); title(c, 'LEVEL %d/4' % lv, 135, 121, 2, WHITE, plate=INK) if b >= self.S - .3 else None
        elif b < self.R:
            word('WHERE IS', 'THE ' + T + '?')
            for j, x in enumerate(self.xs): slab(c, x - 13, 357, x + 13, 384, GOLD, hi=CREAM); title(c, str(j + 1), int(x) + 1, 360, 3, WHITE)
        elif rep:
            if b < self.R + 2.2: word('AND DID YOU', 'SEE THIS?' if self.miss == 'stage' else 'HEAR THIS?', (255, 130, 120))
            elif self.miss == 'stage': word(*ACTS[self.act], top=(255, 130, 120))
            else: word('THE DRUMS LEFT', 'FOR %d BARS' % round((self.gap[1] - self.gap[0]) / 4), (255, 130, 120)) if b >= self.R + 4 else word('LISTEN', 'TO THE DRUMS', (255, 130, 120))
            if ax is not None or self.miss == 'drums': self.ring(c, 135 if ax is None else ax, 256, 84 if self.act != 'canoe' else 100, 70, b)
        elif self.miss == 'stage' and b < self.N - 2.6:
            word(*CHANGES[self.change], top=(255, 130, 120)); self.ring(c, 135, 218, 118, 76, b)
        else: word('NOW TRY', 'BOTH' if self.miss == 'stage' else 'TO HEAR IT')
        return np.clip(c, 0, 255)

    def ring(self, c, x, y, rx, ry, b):
        """A dashed ring that creeps round: 28 short bars."""
        for j in range(28):
            a = 2 * math.pi * (j / 28 + b / 56); q = (x + rx * math.cos(a), y + ry * math.sin(a)); e = (x + rx * math.cos(a + .13), y + ry * math.sin(a + .13)); line(c, [q, e], INK, 7)
        for j in range(28):
            a = 2 * math.pi * (j / 28 + b / 56); q = (x + rx * math.cos(a), y + ry * math.sin(a)); e = (x + rx * math.cos(a + .13), y + ry * math.sin(a + .13)); line(c, [q, e], (255, 84, 84) if j % 2 else WHITE, 4)

    def kit(self, v, vb):
        """The drums variant: the drummer sits there all along, and in the gap he has simply stopped."""
        y = FLOOR - Y0; on = not self.gap[0] <= vb < self.gap[1]; h = abs(math.sin(math.pi * vb)) if on else 0; person(v, 135, y - 14, 'blue', arms=(-.2 + .8 * h, -.2 + .8 * (1 - h if on else 0)), sit=True, legs=False)
        for d in (-1, 1): line(v, [(135 + d * 52, y), (135 + d * 52, y - 62)], INK, 3); ell(v, 135 + d * 52, y - 62 + (2 * h if d > 0 else 0), 20, 4, GOLD)
        ell(v, 135, y - 20, 25, 22, (226, 64, 80)); ell(v, 135, y - 20, 19, 17, CREAM); [slab(v, 135 + d * 33 - 13, y - 34, 135 + d * 33 + 13, y - 14, (226, 64, 80)) for d in (-1, 1)]

    # ---- the sound
    def check_drums(self):
        np = self.np; import soundfile as sf; off = float(self.song.get('stems_start_sec') or 0); a, b = (self.t0 + q * self.g for q in self.gap); lev = {}
        for s in ('Drums', 'Bass', 'Vocals', 'Other'):
            p = os.path.join(self.dir, 'stems', s + '.ogg')
            if not os.path.exists(p) or sf.info(p).duration + off < b: print('not rendered: no %s stem here' % s); sys.exit(3)
            sr = sf.info(p).samplerate; y, _ = sf.read(p, start=max(0, int((a - off) * sr)), frames=int((b - a) * sr), dtype='float32', always_2d=True); lev[s] = float(np.sqrt(np.mean(y ** 2)) + 1e-9)
        rest = math.sqrt(sum(lev[s] ** 2 for s in lev if s != 'Drums'))
        if lev['Drums'] < .35 * rest or rest < .02: print('not rendered: the drums would hardly be missed here (%.2f)' % (lev['Drums'] / rest)); sys.exit(3)

    def sound(self):
        """The song from t0, cut to the sample. drums: the gap without its drums, and the replay is that stretch once more."""
        np = self.np; import soundfile as sf
        sr = sf.info(self.master).samplerate; f = lambda b: int(round(b * self.g * sr)); y, _ = sf.read(self.master, start=int(round(self.t0 * sr)), frames=f(self.N), dtype='float32', always_2d=True); y = y.copy()
        if self.miss == 'drums':
            from scipy.signal import resample_poly
            off = float(self.song.get('stems_start_sec') or 0); st = {}
            for s in ('Drums', 'Bass', 'Vocals', 'Other'):
                p = os.path.join(self.dir, 'stems', s + '.ogg'); q = sf.info(p).samplerate; z, _ = sf.read(p, start=max(0, int(round((self.t0 - off) * q))), frames=int(self.T * q) + 1, dtype='float32', always_2d=True); z = resample_poly(z, sr, q, axis=0).astype(np.float32)[:len(y)]; z = np.pad(z, ((0, len(y) - len(z)), (0, 0))); st[s] = z if z.shape[1] == y.shape[1] else np.repeat(z[:, :1], y.shape[1], 1)
            a, b = f(self.gap[0]), f(self.gap[1]); rest = st['Bass'] + st['Vocals'] + st['Other']; full = rest + st['Drums']; g = float((full * y).sum() / ((full ** 2).sum() + 1e-9)); e = np.zeros(len(y), np.float32); e[a:b] = 1; r = int(.004 * sr); e = np.convolve(e, np.ones(r) / r, 'same')[:, None]; y = y * (1 - e) + rest * g * e
            A, Z, L = f(self.R), f(self.Z), f(self.gap[0] - 4); cut = y[L:L + Z - A].copy(); w = int(.006 * sr); fade = np.linspace(0, 1, w)[:, None]; tail = y[f(self.Q):f(self.Q) + len(y) - Z].copy()
            for z in (cut, tail): z[:w] *= fade; z[-w:] *= fade[::-1]
            y[A - w:A] *= fade[::-1]; y[A:A + len(cut)] = cut; y[Z:Z + len(tail)] = tail
        fi, fo = int(.008 * sr), int(.012 * sr); y[:fi] *= np.linspace(0, 1, fi)[:, None]; y[-fo:] *= np.linspace(1, 0, fo)[:, None]; return np.clip(y, -1, 1), sr

    def frame(self, i):
        import cv2
        np = self.np; big = cv2.resize(self.small(i).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST); sp = self.credit_sp; h, w = sp.shape[:2]; x0, y0 = int(W / 2 - w / 2), 1571 - h // 2; a = sp[..., 3:4] / 255.; big[y0:y0 + h, x0:x0 + w] = (big[y0:y0 + h, x0:x0 + w] * (1 - a) + sp[..., :3] * a).astype(np.uint8); return big

    def plan(self):
        sec = lambda b: round(b * self.g, 3)
        return dict(caption='dont lose the ' + self.treat, t0=round(self.t0, 3), t1=round(self.t1, 3), starts_at=self.start + 1, answer=self.answer + 1, count=self.count, swaps=[[sec(self.S + e), {str(p + 1): q + 1 for p, q in m.items()}, l] for _s, e, m, l in self.moves], question=[sec(self.Q), sec(self.R)], replay=[sec(self.R), sec(self.Z)], seen=[sec(self.a0), sec(self.a1)] if self.miss == 'stage' else None, no_drums=[sec(q) for q in self.gap] if self.miss == 'drums' else None)

    def render(self, out):
        import soundfile as sf
        if '--sound' in sys.argv: y, sr = self.sound(); sf.write(out, y, sr); print('sound', out, self.plan()); return
        if '--frames' in sys.argv:
            from PIL import Image
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; cols = min(5, len(fs)); sheet = Image.new('RGB', (360 * cols, 640 * (-(-len(fs) // cols))))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.BOX), ((j % cols) * 360, (j // cols) * 640))
            sheet.save(out); print('sheet', out, self.n, 'frames', self.plan()); return
        y, sr = self.sound(); wav, tmp = out[:-4] + '.b.wav', out[:-4] + '.part.mp4'; sf.write(wav, y, sr)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', os.environ.get('CQ_MAXRATE', '8M'),
                              '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); bad = p.wait(); os.remove(wav)
        if bad: sys.exit('ffmpeg failed')
        os.replace(tmp, out); rec = K.record(); rec['plan'] = self.plan(); rec['own_credit'] = True
        with open(out[:-4] + '.json', 'w') as f: json.dump(rec, f)
        print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 60.0).render(sys.argv[3])
