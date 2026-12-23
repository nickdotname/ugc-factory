"""Birth flowers, March: the daffodil (Narcissus pseudonarcissus and its garden forms): one big flower a stem, six yellow petals
in two rings of three behind a long trumpet, deeper in colour, its mouth flared and frilled; the flower bends over at the neck
under a papery brown sheath; tall flat blue-green leaves. (December's narcissus is its many-flowered white cousin.)
The month list: almanac.com/content/birth-month-flowers-and-their-meanings (March: daffodil), read 2026-12-22.
The panel shows the code under the rule; its last part is typed while the plant grows, one line a part.
"""
FILE = 'march.py'
TITLE, ARTIST, YEAR = 'Daffodil', '', ''
SIGN = ('MARCH', 'daffodil')
PALETTE = dict(accent=(255, 226, 70), hud=(240, 238, 222))
CELL = (7, 12); GRID = (80, 154)
INK = 1.0
# ---
# march's flower, one line at a time
import numpy as np
from bloom import (Scene, Bed, petal, cup, strap, curve, upto,
                   unit, ease, falling)

YELLOW = np.float32([1., .74, .05])
LEMON = np.float32([1., .90, .30])
ORANGE = np.float32([1., .36, .01])
GREEN = np.float32([.15, .42, .18])
PAPER = np.float32([.46, .32, .16])
LOOSE = (-.64, .10, -.1)                   # the petal that lets go


def setup(s):
    global S, G, room
    S, G = s, Scene(s, plant, 'DAFFODIL')
    d = np.hypot(G.x - .1, (G.y - .2) * 1.1)     # a March morning
    glow = np.exp(-1.1 * d ** 2)[..., None]
    room = np.float32([.015, .075, .11]) * glow
    low = np.exp(-(G.y + 1.05) ** 2 / .16)[..., None]
    room += np.float32([.01, .06, .02]) * low + (.008, .020, .026)


def daffodil(bed, at, look, size, six, horn):
    for k in range(6):                  # three behind, three before
        o = six[k]
        if o < 0:                          # this one has fallen
            continue
        P, u, v = petal(at, look, k * np.pi / 3 + .52, size * .98,
                        size * (.20 + .15 * o),
                        .08 + (1.50 - .14 * (k % 2)) * o,
                        -.2 + .30 * o, .9 - .72 * o, tip=.55,
                        ruffle=.10 * o, seed=k, twist=.25 * o,
                        base=.03 * size, fat=.52)
        rib = 1 - .16 * np.sin(6 * np.pi * v) ** 2 * (1 - .5 * u)
        tint = YELLOW * (1 - u)[..., None] + LEMON * u[..., None]
        green = ((1 - u) ** 3 * .5 + .30 * (1 - o) * (1 - u))[..., None]
        tint = tint * rib[..., None] * (1 - green) + GREEN * green
        bed.sheet(P, tint, thin=.7, gloss=.15)
    if horn > .03:                          # the trumpet, mouth frilled
        a = unit(look)
        P, u, t = cup(at, look, .17 * size, .27 * size,
                      .62 * size * horn, .24, .09, 9)
        rib = 1 - .14 * np.cos(18 * t) ** 2
        lip = u[..., None] ** 3
        tint = (YELLOW * (.55 + .45 * u[..., None]) * (1 - lip)
                + ORANGE * 1.15 * lip) * rib[..., None]
        bed.sheet(P, tint, .8, .25)
        for k in range(6):
            w = k * np.pi / 3
            q = at + a * .36 * size * horn
            q = q + np.float32([np.cos(w), np.sin(w), 0]) * .06 * size
            bed.ball(q, .035 * size, YELLOW * 1.3, .5, (1, 2, 1), a)


def draw(i):
    bed, dew, b = Bed(), [], S.beat[i]
    sway = G.rise(i, .34)
    for p in G.p.parts:
        g, kind, a = G.grown(p, i, 3), p['kind'], p['a']
        if kind == 'leaf':                 # flat, upright, blunt
            x, top, w = a
            L = curve([(x * .5, -1.2, .16), (x * .85, -.5, .14),
                       (x, top, .1), (x * 1.12, top + .14, .02)], 40)
            wind = sway + (G.wind(i, x), 0, 0)
            L = upto(L + wind * np.linspace(0, 1.4, 40)[:, None],
                     .5 + .5 * g)
            taper = np.clip(np.linspace(len(L) / 7, 0, len(L)), 0, 1)
            P, v = strap(L, w * np.sqrt(taper), .25)
            stripe = 1 + .28 * np.cos(5 * np.pi * v)[..., None]
            bed.sheet(P, np.float32([.10, .36, .22]) * stripe, .4)
        if kind in ('flower', 'bud'):
            x, y, size, to = a
            wind = sway + (G.wind(i, x), 0, 0)
            if kind == 'bud':
                six = [0] * 6
            elif 'one' in p['kw']:         # this one opens by itself
                six = [G.opened(q['beat'], i, 1.6) for q in G.p.parts
                       if q['kind'] == 'petal']
            else:
                six = [G.opened(p['beat'] + k * .25, i)
                       for k in range(6)]
            if x == LOOSE[0] and b > G.first + 29:
                six[2] = -1
            # it nods, then looks at you
            o = ease(np.mean(six[3:]) * 1.7)
            look = unit(np.float32([to * (.3 + .7 * o), 1.1 - 1.12 * o,
                                    -.25 - .75 * o]))
            neck = np.float32([x, y, .12]) + wind
            at = neck + look * .17 * size - (0, .06 * o * size, 0)
            L = curve([(x * .55, -1.2, .1), (x * .9, -.4, .12),
                       neck], 46)
            bed.tube(L, .032 * (.5 + size), GREEN * 1.15,
                     word=float('one' in p['kw']))
            bend = neck + (0, .05 * size, -.02)
            bed.tube(curve([neck, bend, at], 10), .02, GREEN * 1.2)
            bed.ball(at - look * .04, .06 * size, GREEN, axis=look)
            P, u, v = petal(neck - (0, .04, 0), (.2, 1, .3), 2.2,
                            .40 * size, .07 * size, .15, .9, .8, .8)
            bed.sheet(P, PAPER, .9)     # the sheath it broke out of
            horn = G.opened(G.full, i, 2) if 'one' in p['kw'] \
                else max(0, min(six[3:]))
            daffodil(bed, at, look, size, six, horn)
            dew.append(at + look * .1 + (-size * .5, size * .4, 0))
        if kind == 'fall' and b > p['beat']:
            at, look, turn = falling(LOOSE, b - p['beat'], 1)
            P, u, v = petal(at, look, turn, .30, .10, 1.2, .5, .4, .5)
            bed.sheet(P, LEMON, .8)
    img = room * (1 + .12 * S.pulse[i])
    return G.letters(i, bed, img, dew=dew, heart=(.08, .25),
                     warm=(1.15, 1.02, .80), back=1.0,
                     sky=(.62, .56, .40), exposure=1.35)


def typing(i):
    return G.p.running(S.beat[i])


def plant(f):
    # flat blue-green leaves, straight up out of the cold
    f.leaf(-9, -.40, .10, .062)
    f.leaf(-8, .52, .16, .064)
    f.flower(-6, .10, .24, .56, -.16, one=True)
    f.leaf(0, -.86, -.20, .056)
    f.leaf(1, .30, -.10, .058)
    f.leaf(2, .92, -.12, .056)
    # a papery sheath each, and a neck that bends
    f.bud(3, .66, .58, .26, .3)
    f.flower(6, -.64, .10, .36, .35)
    f.flower(10, .70, -.10, .33, -.30)
    # six petals
    f.petal(14, 'the first one behind')
    f.petal(16, 'in front')
    f.petal(17, 'behind')
    f.petal(19, 'in front')
    f.petal(20, 'behind')
    f.petal(22, 'and the last')
    # and the trumpet
    f.trumpet(24)
    # one petal always goes first
    f.fall(29)
