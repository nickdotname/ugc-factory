"""Birth flowers, January: the snowdrop (Galanthus nivalis): one nodding flower a stem, hung from a thin arched stalk under a
green ovary; three long white outer petals that lift when it is warm enough, three short inner ones, notched, each with a green
mark at the tip; two narrow grey-green leaves. It comes up through the snow.
The month list: almanac.com/content/birth-month-flowers-and-their-meanings (January: carnation and snowdrop), read 2026-12-22.
The panel shows the code under the rule; its last part is typed while the plant grows, one line a part.
"""
FILE = 'january.py'
TITLE, ARTIST, YEAR = 'Snowdrop', '', ''
SIGN = ('JANUARY', 'snowdrop')
PALETTE = dict(accent=(150, 240, 190), hud=(226, 234, 246))
CELL = (7, 12); GRID = (80, 154)
INK = 1.0
# ---
# january's flower, one line at a time
import numpy as np
from bloom import (Scene, Bed, petal, strap, curve, upto,
                   unit, ease, falling)

WHITE = np.float32([.94, .96, 1.])
GREEN = np.float32([.17, .50, .16])
LEAF = np.float32([.16, .40, .30])
SNOW = np.float32([.38, .47, .70])
LOOSE = (.52, -.24, -.1)                     # the petal that lets go


def setup(s):
    global S, G, room
    S, G = s, Scene(s, plant, 'SNOWDROP')
    d = np.hypot(G.x + .1, (G.y - .1) * 1.1)     # first light, cold
    glow = np.exp(-1.2 * d ** 2)[..., None]
    room = np.float32([.04, .10, .20]) * glow
    low = np.exp(-(G.y + .75) ** 2 / .10)[..., None]
    room += np.float32([.16, .06, .12]) * low + (.008, .012, .030)


def bell(bed, top, size, tilt, outer, inner):
    # it hangs: an ovary, three short petals, three long ones
    down = unit(np.float32([tilt, -1, .02]))
    bed.ball(top, .085 * size, GREEN, .5, (.8, 1.25, .8), down)
    at = top + down * .09 * size
    for k in range(3):                     # short, notched, marked
        P, u, v = petal(at, down, k * 2.094 + 2.618, .56 * size,
                        .19 * size, .08 + .10 * inner, .05, .7,
                        tip=0, base=.035 * size, fat=.62, notch=.16)
        mark = np.exp(-((u - .84 + .22 * np.abs(v)) / .09) ** 2)
        mark = np.clip(mark * 1.5, 0, 1)[..., None]
        bed.sheet(P, WHITE * (1 - mark) + (.05, .55, .06) * mark, 1)
    for k in range(3):                     # long, like spoons
        o = outer[k]
        if o < 0:                          # this one has fallen
            continue
        P, u, v = petal(at, down, k * 2.094 + 1.571, .90 * size,
                        (.17 + .10 * o) * size, .05 + .78 * o,
                        .10 - .20 * o, .75 - .35 * o, .45,
                        base=.045 * size, fat=.60)
        rib = 1 - .13 * np.sin(7 * np.pi * v) ** 2 * (1 - .4 * u)
        tint = WHITE * (rib * (.66 + .34 * u))[..., None]
        root = ((1 - u) ** 5)[..., None]
        bed.sheet(P, tint * (1 - root) + GREEN * root, 1.1, .25)
    return at + down * .5 * size


def draw(i):
    bed, dew, b = Bed(), [], S.beat[i]
    for p in G.p.parts:
        g, kind, a = G.grown(p, i, 3), p['kind'], p['a']
        if kind == 'leaf':                 # narrow, blunt, bluish
            x, lean, tall = a
            L = curve([(x, -1.05, .1), (x + lean * .3, -.8, .08),
                       (x + lean, -.95 + tall, 0)], 30)
            L = upto(L, .35 + .65 * g)
            w = np.clip(np.linspace(len(L) / 5, 0, len(L)), 0, 1)
            P, v = strap(L, .036 * np.sqrt(w), .5)
            stripe = 1 + .5 * np.exp(-(v / .2) ** 2)[..., None]
            bed.sheet(P, LEAF * stripe, .35)
        if kind == 'stem':
            x, size, tilt = a
            k = [q for q in G.p.parts if q['a'][:1] == (x,)
                 and q['kind'] == 'petal']
            rise = .50 + .50 * ease((b - p['beat'] + 1) / 8)
            nod = 1.15 * size                # how far it reaches over
            lift = np.float32([G.wind(i, x), 0, 0])
            tall = -1.05 + (.62 + 1.20 * size) * rise
            head = np.float32([x, tall, 0]) + lift
            L = curve([(x * .8, -1.1, .05), (x * .9, -.7, .04),
                       head], 40)
            bed.tube(L, .017 * (.6 + size), GREEN, word=1)
            over = np.sign(tilt) * nod * .34
            hang = head + np.float32([over, .02 * size, -.10])
            arch = curve([head, head + (over * .45, .17 * size, -.03),
                          hang], 24)
            bed.tube(arch, .010 * (.6 + size), GREEN * 1.2)
            P, u, v = petal(head - (0, .02, 0), (over, 1, 0), 1.57,
                            .30 * size, .035, .1, .55, .8, .9)
            bed.sheet(P, GREEN * 1.25, .7)   # the sheath, a green horn
            if k:
                o = [G.opened(q['beat'], i, 2) for q in k]
            else:
                o = [G.opened(p['beat'] + 7 + j, i, 3)
                     for j in range(3)]
            if x == LOOSE[0] and b > G.first + 29:
                o[1] = -1
            tip = bell(bed, hang, size, .14 * np.sign(tilt), o, max(o))
            dew.append(tip + np.float32([.04, .10 * size, -.2]))
        if kind == 'fall' and b > p['beat']:
            at, look, turn = falling((.68, -.24, -.1), b - p['beat'], 2)
            P, u, v = petal(at, look, turn, .26, .07, 1.2, .5, .6, .1)
            bed.sheet(P, WHITE, .6)
    # the snow it comes up through, with a hollow where it melts
    x = np.linspace(-1.3, 1.3, 70)
    z = np.linspace(-1.1, 1.9, 24)
    X, Z = np.meshgrid(x, z)
    Y = -.90 + .05 * np.sin(2.3 * X + 1) + .03 * np.sin(5 * X + 2 * Z)
    Y -= .10 * np.exp(-((X + .1) ** 2 + (Z - .05) ** 2) / .06)
    P = np.stack([X, Y + .05 * Z, Z], -1).astype(np.float32)
    bed.sheet(P[::-1], SNOW, 0, .1)
    img = room * (1 + .12 * S.pulse[i])
    return G.letters(i, bed, img, snow=1, dew=dew, heart=(.05, .1),
                     sky=(.80, .92, 1.35), back=1.3)


def typing(i):
    return G.p.running(S.beat[i])


def plant(f):
    # under the snow it is already warm enough
    f.leaf(-9, -.20, -.34, .85)
    f.leaf(-8, .10, .36, .95)
    f.stem(-7, -.24, .84, 1)
    f.leaf(0, .52, .22, .60)
    # two more come up beside it
    f.stem(1, .52, .46, 1)
    f.leaf(3, .78, .24, .50)
    f.stem(5, -.66, .40, -1)
    f.leaf(8, -.88, -.20, .45)
    # three long petals lift, one at a time
    f.petal(14, -.24, 'left')
    f.petal(18, -.24, 'right')
    f.petal(22, -.24, 'and the last')
    # and under them, three small ones with a green mark
    f.light(24)
    # one petal always goes first
    f.fall(29)
