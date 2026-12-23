"""Birth flowers, February: the violet (Viola odorata, the sweet violet): five petals, two up, two to the sides, the lowest one
broad and notched with dark lines that lead bees to a white throat; a thin stalk bent over like a hook; heart-shaped leaves with
small blunt teeth.
The month list: almanac.com/content/birth-month-flowers-and-their-meanings (February: violet and primrose), read 2026-12-22.
The panel shows the code under the rule; its last part is typed while the plant grows, one line a part.
"""
FILE = 'february.py'
TITLE, ARTIST, YEAR = 'Violet', '', ''
SIGN = ('FEBRUARY', 'violet')
PALETTE = dict(accent=(206, 150, 255), hud=(234, 228, 246))
CELL = (7, 12); GRID = (80, 154)
INK = 1.0
# ---
# february's flower, one line at a time
import numpy as np
from bloom import (Scene, Bed, petal, heart, curve, upto,
                   unit, ease, falling)

DEEP = np.float32([.30, .06, .80])
PALE = np.float32([.62, .34, 1.])
DARK = np.float32([.07, .01, .22])
WHITE = np.float32([1., .98, .92])
GREEN = np.float32([.17, .44, .11])
# where round the flower, how long, how wide, how far it leans
FIVE = [(118, .92, .36, 1.30), (62, .92, .36, 1.30),
        (194, .86, .33, 1.22), (-14, .86, .33, 1.22),
        (-90, 1.0, .46, 1.12)]
LOOSE = (.62, -.02, -.2)                   # the petal that lets go


def setup(s):
    global S, G, room
    S, G = s, Scene(s, plant, 'VIOLET')
    d = np.hypot(G.x, (G.y - .2) * 1.1)     # the end of winter, dusk
    glow = np.exp(-1.4 * d ** 2)[..., None]
    room = np.float32([.07, .12, .06]) * glow
    room += np.float32([.008, .018, .022])


def face(bed, at, look, size, five):
    for k, (turn, long, wide, lean) in enumerate(FIVE):
        o = five[k]                        # 0 a bud, 1 open
        if o < 0:                          # this one has fallen
            continue
        low = k == 4
        P, u, v = petal(at, look, np.radians(turn), size * long,
                        size * wide * (.45 + .55 * o),
                        .12 + (lean - .12) * o, -.2 + .5 * o,
                        .9 - .6 * o, tip=0, ruffle=.09 * o, seed=k,
                        base=.03 * size, fat=.62,
                        notch=.14 * o if low else .03)
        edge = u[..., None] ** 1.3
        tint = DEEP * (1 - edge) + PALE * edge
        # dark lines run down to the throat, most on the lowest one
        line = np.cos((6 if low else 5) * np.pi * v * (1 - .3 * u))
        line = np.clip(line * 3 - 1.2, 0, 1)
        line = line * np.clip(2 - 2.4 * u, 0, 1)
        line = (line * (1 if low else .6))[..., None]
        throat = np.clip(1.5 - u * (3.4 if low else 5), 0, 1)[..., None]
        tint = tint * (1 - throat) + WHITE * throat
        tint = tint * (1 - line) + DARK * line
        bed.sheet(P, tint, thin=.8, gloss=.12)
    if min(five[:4]) > .3:                   # the gold in its throat
        a = unit(look)
        bed.ball(at + a * .07 * size, .055 * size, (1.5, .60, .04),
                 .6, (.8, 1.2, .8), a)


def draw(i):
    bed, dew, b = Bed(), [], S.beat[i]
    for p in G.p.parts:
        g, kind, a = G.grown(p, i, 3), p['kind'], p['a']
        if kind == 'leaf':
            x, y, size = a
            deep = .25 - .3 * (y < -.6)
            top = np.float32([x, y - .5 * (1 - g), deep])
            top[0] += G.wind(i, x) * .5
            L = curve([(x * .3, -1.2, .2), (x * .8, y - .3, .3),
                       top], 20)
            bed.tube(L, .016, GREEN * .9)
            up = (x * .9, -.35, -.6)
            P, u, t = heart(top, up, (x * .3, .75, -.6),
                            size * (.35 + .65 * g))
            vein = np.clip(np.cos(9 * t) * 4 - 3, 0, 1) * u
            tint = GREEN * (.75 + .35 * u + .9 * vein)[..., None]
            bed.sheet(P, tint, .4, .5)
            dew.append(top + np.float32(up) * size * .5 - (0, 0, .1))
        if kind in ('flower', 'bud'):
            x, y, size = a
            grow = ease((b - p['beat'] + (4 if y > .2 else 1)) / 9)
            y = y - .45 * (1 - grow)
            at = np.float32([x + G.wind(i, x) * 1.3, y, -.25])
            hook = at + (.02, .30 * size + .10, .30)
            L = curve([(x * .3, -1.2, .15), (x * .7, y - .55, .16),
                       hook + (0, -.12, .05), hook,
                       at + (0, .03, .06)], 60)
            bed.tube(L[:46], .017, GREEN * 1.1, word=float(y > .2))
            bed.tube(L[45:], .015, GREEN * 1.1 + DEEP * .15)
            if kind == 'bud':
                five = [0] * 5
            elif 'one' in p['kw']:         # this one opens by itself
                five = [G.opened(q['beat'], i, 1.7) for q in G.p.parts
                        if q['kind'] == 'petal']
            else:
                five = [G.opened(p['beat'] + k * .25, i)
                        for k in range(5)]
            if x == LOOSE[0] and b > G.first + 29:
                five[1] = -1
            # a bud hangs; then it looks up
            o = ease(np.mean(five) * 1.6)
            look = np.float32([-.15 - x * .1, -.95 + .90 * o,
                               -.35 - .65 * o])
            face(bed, at, unit(look), size * (.7 + .3 * grow), five)
            for k in range(3):               # the green it hangs from
                P, u, v = petal(at + (0, .02, .05), look,
                                1.57 + 2 * (k - 1), .20 * size,
                                .07 * size, .9, .2, .4, .9)
                bed.sheet(P, GREEN, .3)
        if kind == 'fall' and b > p['beat']:
            at, look, turn = falling(LOOSE, b - p['beat'], 1)
            P, u, v = petal(at, look, turn, .22, .09, 1.2, .5, .4, 0)
            bed.sheet(P, DEEP + (PALE - DEEP) * u[..., None], .8)
    img = room * (1 + .12 * S.pulse[i])
    return G.letters(i, bed, img, dew=dew, heart=(0, .25),
                     warm=(1.05, .92, .78), back=1.0)


def typing(i):
    return G.p.running(S.beat[i])


def plant(f):
    # heart-shaped leaves first, close to the ground
    f.leaf(-9, -.52, -.40, .50)
    f.leaf(-8, .56, -.48, .48)
    f.flower(-6, .0, .26, .50, one=True)
    f.leaf(0, -.92, -.62, .44)
    f.leaf(1, .98, -.66, .40)
    f.leaf(2, .06, -.60, .50)
    # each stalk bends over like a hook before it opens
    f.bud(3, .36, .62, .16)
    f.flower(5, -.70, .18, .29)
    f.flower(9, .62, .06, .31)
    # five petals: two up, two out, and one to land on
    f.petal(14, 'up, left')
    f.petal(16, 'up, right')
    f.petal(18, 'left')
    f.petal(20, 'right')
    f.petal(22.6, 'the landing place, with its lines')
    f.light(24)
    # one petal always goes first
    f.fall(29)
