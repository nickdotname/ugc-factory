"""Living scene: a street crossing in the rain at night, seen from straight above. Umbrellas cross for three bars, a
cab takes the fourth, the signal's reflection on the wet road turns with them, and a ripple opens under every step.
Our own picture, painted by the code below one small cell at a time. The panel shows the code under the rule.

Built 2026-12-10 after the reference Dylan sent (docs/brain/research/ascii.md, fifth pass): ten thousand small square
cells with a mark in every one (a dash where it is dark, a bigger dot the brighter it is, a stroke along an edge) and
each cell's own colour behind its mark, so the picture is solid; and things that happen on the music's own bars, told
in the comments. The first scene on the dot grid (page.py BACKING / INK).
"""
FILE = 'crossing.py'
TITLE, ARTIST, YEAR = 'Crossing', '', ''
PALETTE = dict(accent=(255, 96, 170), hud=(230, 226, 240))
CELL = (10, 10); GRID = (96, 108)
BACKING, INK = .32, 1.1
# ---
# a crossing in the rain, from above. the umbrellas have
# three bars of every four; the cab has the last.
import numpy as np
from ink import noise, slope

DOTS = np.array(list('-·•●●'))
KERB_A, KERB_B = 24, 72           # the road lies between, rows
LEFT, RIGHT = 34, 74              # the crossing, columns
COATS = [(255, 64, 84), (255, 208, 60), (244, 246, 255),
         (70, 150, 255), (60, 224, 150), (255, 120, 204),
         (156, 116, 255), (255, 150, 60)]
SIGNS = [(10, 6, (255, 40, 150)), (98, 92, (40, 220, 255)),
         (102, 8, (255, 176, 50)), (6, 88, (150, 90, 255))]
WALK, STOP, CAB = (60, 255, 150), (255, 50, 60), (255, 200, 40)


def setup(s):
    global S, X, Y, pool, drops, who
    S = s
    Y, X = np.mgrid[0:s.R, 0:s.C].astype(np.float32)
    # the puddles lie where this noise is high; they never move
    pool = np.clip(noise(X / 30, Y / 22, 0, s.seed, 3) * 3 - 1.2, 0, 1)
    r = np.random.default_rng(s.seed)
    drops = r.uniform(0, 1, (90, 3))
    # each walker: a lane, the beat they step off, how long it takes
    who = [(LEFT + 4 + (RIGHT - LEFT - 8) * (k * .618 % 1),
            r.uniform(0, 6.5), r.uniform(4, 5)) for k in range(10)]


def disc(cx, cy, r):
    # 1 inside a soft-edged circle, the distance, the angle round it
    dx, dy = X - cx, Y - cy
    d = np.hypot(dx, dy)
    return np.clip(r + .5 - d, 0, 1), d, np.arctan2(dy, dx)


def draw(i):
    t = i / S.fps
    b = S.beat[i]
    now = b - S.beat[0] + 5               # open with the road full
    bar, at = int(now // 16), now % 16    # four bars, and where in them
    kick = S.pulse[i]
    road = (Y > KERB_A) & (Y < KERB_B)
    # wet asphalt, paving on the two pavements
    img = np.zeros((S.R, S.C, 3), np.float32) + (20, 26, 44)
    slab = ((X % 9 < 1) | (Y % 9 < 1)) & ~road
    img[~road] = (46, 50, 66)
    img[slab] = (30, 34, 48)
    line = np.full((S.R, S.C), np.nan, np.float32)
    kerb = (np.abs(Y - KERB_A) < 1) | (np.abs(Y - KERB_B) < 1)
    img[kerb] = (96, 100, 120)
    line[kerb] = 0
    stripe = road & (X > LEFT) & (X < RIGHT) & ((Y - KERB_A) % 8 < 4)
    img[stripe] = (190, 194, 204)
    # four signs off the edge of the picture colour the wet road
    wet = .35 + .65 * pool
    shine = noise(X / 14, Y / 40, 2.2 * t, S.seed + 1, 2)
    for sx, sy, hue in SIGNS:
        near = np.exp(-((X - sx) ** 2 + (Y - sy) ** 2) / 1500)
        img += near[..., None] * wet[..., None] * np.array(hue) \
            * (.45 + .5 * shine[..., None]) * (.8 + .3 * kick)
    # the signal: walk until beat 12, then it is the cab's
    go = at < 12
    glow = np.exp(-((X - RIGHT - 9) ** 2 + (Y - KERB_B + 5) ** 2) / 90)
    lamp = np.array(WALK if go else STOP)
    img += glow[..., None] * lamp * wet[..., None]
    # rain: every drop opens a ring that fades as it widens
    for dx, dy, ph in drops:
        age = (t * 1.4 + ph) % 1
        ring, d, a = disc(dx * S.C, dy * S.R, 4.5 * age)
        rim = ring * (d > 4.5 * age - 1.2) * (1 - age)
        img += rim[..., None] * 70 * wet[..., None]
        line = np.where(rim > .4, a + np.pi / 2, line)
    # the cab comes through on bar 4, lamps first
    if not go:
        cx = -30 + (S.C + 60) * (at - 12) / 4
        cy = KERB_A + 13
        fx, fy = X - cx, Y - cy
        body = (fx / 19) ** 4 + (fy / 8) ** 4 < 1
        ahead = np.clip(fx - 18, 0, None)
        beam = np.clip(1 - np.abs(fy) / (4 + .3 * ahead), 0, 1)
        beam *= np.exp(-ahead / 24) * (fx > 18)
        img += beam[..., None] * np.array((255, 236, 190)) * .9
        tail = np.exp(-((fx + 21) ** 2 + fy ** 2) / 46)
        img += tail[..., None] * np.array(STOP)
        img[body] = CAB
        roof = body & (np.abs(fx + 2) < 9) & (np.abs(fy) < 6.5)
        img[roof] = (224, 170, 30)
        glass = body & (np.abs(fy) < 6) & ((np.abs(fx - 9) < 2)
                                           | (np.abs(fx + 12.5) < 1.5))
        img[glass] = (36, 48, 84)
        img[(np.abs(fx + 2) < 2) & (np.abs(fy) < 1.5)] = (255, 255, 240)
        lamp = body & (fx > 16) & (np.abs(np.abs(fy) - 5) < 1.6)
        img[lamp] = (255, 252, 230)
        rim = body & ((fx / 17.6) ** 4 + (fy / 6.8) ** 4 > 1)
        along = np.arctan2(fx / 19 ** 2, -fy / 8 ** 2)
        line = np.where(rim, along, line)
    # the umbrellas: off the kerb on their beat, a ripple a step
    for k, (lane, start, takes) in enumerate(who):
        down = (k + bar) % 2 == 0
        u = (at - start) / takes
        if u < -.75 or u > 1.75:
            continue                       # still round the corner
        y = KERB_A - 6 + (KERB_B - KERB_A + 12) * u
        y = y if down else S.R - 1 - y
        y += .8 * np.sin(np.pi * b)        # a bob on every step
        shade, d, a = disc(lane + 2, y + 2, 5.5)
        img *= 1 - .55 * shade[..., None]
        top, d, a = disc(lane, y, 5.5)
        rib = np.abs(np.sin(4 * a)) < .22
        tone = (1.05 - .09 * d) * np.where(rib, .62, 1)
        hue = np.array(COATS[k % len(COATS)], np.float32)
        img = np.where(top[..., None] > .5, hue * tone[..., None], img)
        img[d < 1] = (250, 250, 250)       # the tip
        line = np.where((top > .5) & rib & (d > 1.5), a, line)
        line = np.where((top > .5) & ~rib, np.nan, line)
        out = 9 * (b % 1)
        step, d, a = disc(lane, y, out)
        splash = step * (d > out - 1.3) * (1 - b % 1) * (top < .5)
        img += splash[..., None] * 60 * pool[..., None]
    # a mark for every cell: a dash in the dark, a bigger dot the
    # brighter it is, a stroke where something has an edge
    img = np.clip(img, 0, 255)
    v = img.max(-1) / 255
    ch = DOTS[np.minimum(4, (v ** .8 * 5).astype(int))]
    ch = np.where(np.isnan(line), ch, slope(np.nan_to_num(line)))
    return ch, np.clip(img * 1.15, 0, 255)
