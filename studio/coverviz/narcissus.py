"""Birth flowers, December: the narcissus, here the paperwhite (Narcissus papyraceus): up to a dozen small white flowers on one
stem, six broad petals each in two rings of three, a short white crown, gold anthers, grey-green strap leaves, a papery sheath
where the flower stalks meet. Grown on wet pebbles indoors, it flowers in December.
The month list: almanac.com/content/birth-month-flowers-and-their-meanings (December: narcissus and holly), read 2026-12-22.
The panel shows the code under the rule; its last part is typed while the plant grows, one line a part.
"""
FILE = 'december.py'
TITLE, ARTIST, YEAR = 'Narcissus', '', ''
SIGN = ('DECEMBER', 'narcissus')
PALETTE = dict(accent=(255, 214, 120), hud=(226, 232, 246))
CELL = (7, 12); GRID = (80, 154)
INK = 1.0
# ---
# december's flower, one line at a time
import numpy as np
from bloom import (Scene, Bed, petal, cup, strap, curve,
                   upto, unit, ease, falling)

WHITE = np.float32([.93, .94, .97])
GREEN = np.float32([.16, .46, .20])
GOLD = np.float32([1., .62, .06])
TOP = np.float32([.02, .16, .05])          # where the stalks meet
LOOSE = (-.42, -.26, -.2)                  # the one that lets go


def setup(s):
    global S, G, room
    S, G = s, Scene(s, plant, 'NARCISSUS')
    d = np.hypot(G.x, (G.y - .3) * 1.1)     # a winter night
    glow = np.exp(-1.3 * d ** 2)[..., None]
    room = np.float32([.025, .055, .19]) * glow
    room += np.float32([.012, .010, .040])


def blossom(bed, at, look, size, rings, crown):
    # two rings of three petals, a crown, six anthers
    for k in range(6):
        o = rings[k]                       # 0 a bud, 1 open
        if o < 0:                          # this one has fallen
            continue
        P, u, v = petal(at, look, k * np.pi / 3 + .5,
                        size, size * (.19 + .13 * o),
                        lean=.10 + (1.38 - .13 * (k % 2)) * o,
                        curl=-.25 + .50 * o, cup=.9 - .62 * o,
                        tip=.75, ruffle=.05 * o, seed=k,
                        base=.02 * size, fat=.50)
        vein = 1 - .10 * np.sin(9 * np.pi * v) ** 2 * (1 - u)
        green = (1 - u) ** 3 * (.8 - .3 * o) + .15 * (1 - o)
        tint = WHITE * (vein * (.72 + .28 * u))[..., None]
        tint = tint * (1 - green[..., None]) + GREEN * green[..., None]
        bed.sheet(P, tint, thin=.55, gloss=.15)
    if crown > .02:
        a = unit(np.float32(look))
        P, u, t = cup(at + a * .03 * size, look, .17 * size,
                      .29 * size, .20 * size * crown, .30, .06)
        warm = (1 - u[..., None]) ** .8
        bed.sheet(P, WHITE * (1 - warm) + GOLD * warm, .9, .2)
        bed.ball(at + a * .02, .17 * size, (.62, .66, .10),
                 stretch=(1, .3, 1), axis=look)
        for k in range(6):
            w = k * np.pi / 3
            q = at + a * .20 * size * crown
            q = q + np.float32([np.cos(w), np.sin(w), 0]) * .11 * size
            bed.ball(q, .05 * size, GOLD * 1.6, .8)


def draw(i):
    bed, dew, b = Bed(), [], S.beat[i]
    sway = G.rise(i) + (G.wind(i), 0, 0)
    for p in G.p.parts:
        g, kind, a = G.grown(p, i), p['kind'], p['a']
        if kind == 'leaf':
            x, top, w = a
            L = curve([(x * .35, -1.15, .10), (x * .8, -.4, .06),
                       (x, top, .0), (x * 1.32, top + .16, -.1)], 40)
            L = upto(L + sway * np.linspace(0, 1.6, 40)[:, None],
                     .55 + .45 * g)
            taper = np.sqrt(np.clip(np.linspace(len(L) / 12, 0,
                                                len(L)), 0, 1))
            P, v = strap(L, w * taper)
            stripe = 1 + .25 * np.cos(4 * np.pi * v)[..., None]
            bed.sheet(P, np.float32([.13, .36, .24]) * stripe, .35)
        if kind == 'stem':
            L = curve([(.02, -1.15, .06), (-.02, -.5, .05), TOP], 40)
            L = L + sway * np.linspace(0, 1, 40)[:, None]
            bed.tube(L, .030, GREEN, word=1)
        if kind == 'sheath':
            P, u, v = petal(TOP + sway, (-.5, .5, .1), 2.2, .30, .07,
                            .5, .9, .8, .8)
            bed.sheet(P, (.42, .30, .16), .8)
        if kind == 'fall' and b > p['beat']:
            at, look, turn = falling(LOOSE, b - p['beat'], 1)
            P, u, v = petal(at, look, turn, .24, .075, 1.2, .6, .5,
                            .75)
            bed.sheet(P, WHITE, .6)
        if kind in ('flower', 'bud'):
            x, y, size = a[:3]
            at = np.float32([x, y, -.10 - .3 * size]) + sway * 1.4
            look = unit(np.float32([x * .75, (y - .22) * .8, -1]))
            if kind == 'bud':
                at, look = at + (0, 0, .1), unit(at - TOP)
                rings = [0] * 6
            elif 'one' in p['kw']:         # this one opens by itself
                beats = [q['beat'] for q in G.p.parts
                         if q['kind'] == 'petal']
                rings = [G.opened(t, i, 1.6) for t in beats]
                o = ease(np.mean(rings) * 1.6)     # it turns to you
                up = np.float32([.2, 1, -.5])
                look = unit(look * o + up * (1 - o))
                at = at - (0, .12 * (1 - o), 0)
            else:
                rings = [G.opened(p['beat'] + k * .22, i)
                         for k in range(6)]
                if a[0] == LOOSE[0] and b > G.first + 29:
                    rings[4] = -1
            size = size * (.62 + .38 * ease((b - G.first + 6) / 8))
            mid = (TOP + sway + at) / 2 + (0, .05, .05)
            bed.tube(curve([TOP + sway, mid, at - look * .05], 14),
                     .013, GREEN)
            bed.ball(at - look * .03, .034, GREEN, axis=look)
            crown = min(rings[:4]) if 'one' not in p['kw'] else \
                G.opened(G.full, i, 2)
            blossom(bed, at, look, size, rings, max(crown, 0))
            dew.append(at + look * .1 + (size * .55, size * .3, 0))
    img = room * (1 + .12 * S.pulse[i])
    return G.letters(i, bed, img, snow=.8, dew=dew, heart=(0, .3))


def typing(i):
    return G.p.running(S.beat[i])


def plant(f):
    # it stands in wet pebbles; the leaves come first
    f.leaf(-8, -.62, -.02, .062)
    f.leaf(-7, .58, .10, .060)
    f.stem(-6)
    f.flower(-5, .0, .26, .45, one=True)
    f.leaf(0, -.34, .02, .050)
    f.leaf(1, .30, -.16, .054)
    # a papery sheath splits: up to a dozen buds in it
    f.sheath(2)
    f.bud(3, .14, .80, .17)
    f.bud(4, -.22, .66, .16)
    # the outer flowers open first
    f.flower(5, -.60, .20, .27)
    f.flower(8, .56, .50, .29)
    f.flower(11, -.42, -.26, .24)
    f.flower(14, .55, -.10, .26)
    # the last one, petal by petal
    f.petal(16, 'first of the outer three')
    f.petal(17, 'the first inner one')
    f.petal(18, 'second outer')
    f.petal(19, 'second inner')
    f.petal(20, 'third outer')
    f.petal(22, 'and the last')
    f.crown(24)
    # one petal always goes first
    f.fall(29)

