"""The residents of Sing Town (village.py): thirteen different ones and an empty cabin, each with a face that looks up and a mouth.
Dylan (2026-12-26): "A little too many mushroom houses tho let's vary it up a little more and bring more stuff in".
make(W, b, m) builds one into the group b, about 1.1 wide, standing on z = 0, and calls m(place, size) where the mouth is; the number is how tall it is (its name tag sits there)."""
import math
from land import PI
TAU = math.tau


def eyes(W, g, z, r, y, gap, x=0, shut=False, col='#141026'):
    for s in (-1, 1):
        if shut: W.wire([(x + s * gap - r, y - .02, z), (x + s * gap, y - .05, z - r * .5), (x + s * gap + r, y - .02, z)], r * .22, W.mat(col, 'matte'), parent=g)
        else: W.ball(r, W.mat('#fffbe6', 'matte', glow=.5), (x + s * gap, y, z), sub=3, parent=g); W.ball(r * .55, W.mat(col, 'matte'), (x + s * gap, y - r * .62, z + r * .34), sub=2, parent=g)


def mushroom(W, b, m):
    M = lambda c: W.mat(c, 'matte'); W.cyl(.43, .98, M('#fbe8c0'), parent=b, n=20); W.lathe([(0, .86), (.56, .84), (.60, .90), (.50, 1.10), (.30, 1.34), (.12, 1.56), (0, 1.66)], M('#e0554a'), parent=b, n=22)
    for a in range(5): W.ball(.075, M('#fff4d8'), (.47 * math.cos(a * 1.31), .47 * math.sin(a * 1.31), 1.13), (1, 1, .5), sub=2, parent=b)
    eyes(W, b, 1.18, .112, -.37, .20); m((0, -.43, .34), .17); return 2.0


def chick(W, b, m):
    """New: just out of the egg."""
    M = lambda c: W.mat(c, 'matte'); y = M('#ffd84a'); W.ball(.44, y, (0, 0, .92), (1, .95, 1), sub=4, parent=b); W.lathe([(0, .02), (.30, .04), (.50, .30), (.54, .58), (.48, .60), (0, .50)], M('#fff6e4'), parent=b, n=24)
    for k in range(11): a = k * TAU / 11; W.cone(.17, .24, M('#fff6e4'), (.47 * math.cos(a), .47 * math.sin(a), .52), (.18 * math.sin(a), -.18 * math.cos(a), 0), b, 4)
    for s in (-1, 1): W.ball(.17, M('#f7b92e'), (s * .44, -.02, .92), (.45, .8, 1), sub=3, parent=b)
    W.cone(.08, .22, y, (0, 0, 1.33), (.3, .3, 0), b, 6); W.cone(.06, .18, y, (.05, 0, 1.33), (.1, -.5, 0), b, 6); eyes(W, b, 1.10, .11, -.34, .19); W.ring(.12, .05, M('#f08030'), (0, -.42, .86), (PI / 2 - .25, 0, 0), parent=b, n=16, k=6); m((0, -.42, .86), .11); return 1.85


def penguins(W, b, m):
    """Friends: two."""
    M = lambda c: W.mat(c, 'matte'); W.lathe([(0, 0), (.66, 0), (.62, .12), (0, .14)], M('#dff2ff'), parent=b, n=9)
    for s, h in ((-1, 1.0), (1, .84)):
        g = W.group((s * .27, 0, .12), (0, -s * .10, 0), h, parent=b); W.ball(.30, M('#33427a'), (0, 0, .46), (1, .9, 1.5), sub=4, parent=g); W.ball(.24, M('#fffaf0'), (0, -.12, .40), (.95, .8, 1.45), sub=3, parent=g); eyes(W, g, .80, .085, -.21, .11); W.ball(.10, M('#33427a'), (s * .29, -.02, .44), (.5, .8, 2.0), (0, -s * .4, 0), sub=2, parent=g)
        for q in (-1, 1): W.ball(.09, M('#ff9a3a'), (q * .12, -.24, .02), (1, 1.3, .5), sub=2, parent=g)
        W.ring(.075, .035, M('#ff9a3a'), (0, -.30, .64), (PI / 2 - .3, 0, 0), parent=g, n=12, k=6); m((0, -.30, .64), .07, g)
    W.ring(.24, .06, M('#e8506a'), (-.27, 0, .74), (.1, .1, 0), parent=b, n=16, k=6); return 1.75


def teapot(W, b, m):
    M = lambda c: W.mat(c, 'matte'); c = M('#4f9be0'); W.lathe([(0, 0), (.34, .02), (.52, .28), (.54, .56), (.42, .84), (.30, .92), (0, .92)], c, parent=b, n=24); W.lathe([(.34, .90), (.30, 1.0), (.10, 1.10), (0, 1.10)], M('#fff4d8'), parent=b, n=20); W.ball(.10, M('#ffcf5a'), (0, 0, 1.18), sub=2, parent=b)
    W.wire([(.44, -.02, .34), (.66, -.04, .46), (.70, -.06, .74), (.84, -.08, .90)], .085, c, parent=b); W.wire([(-.44, 0, .74), (-.72, 0, .72), (-.74, 0, .40), (-.48, 0, .30)], .055, M('#fff4d8'), parent=b)
    for k in range(7): a = PI + .3 + k * .42; W.ball(.05, M('#fff4d8'), (.52 * math.cos(a), .52 * math.sin(a), .30 + .05 * (k % 2)), sub=1, parent=b)
    for k in range(4): p = W.ball(.10, W.mat('#f4f2ff', 'matte'), (.86, -.08, 1.0), sub=2, parent=b); W.move(p, lambda t, k=k: (lambda u: dict(dz=1.0 * u, dx=.25 * u, scale=max(.01, .4 + u) * (1 - u ** 3)))((t * .7 + k / 4) % 1))
    eyes(W, b, .84, .115, -.42, .20); m((0, -.53, .46), .14); return 1.8


def castle(W, b, m):
    """Keep."""
    M = lambda c: W.mat(c, 'matte'); s, d = M('#e6b8c8'), M('#c98fae'); W.box((.80, .60, .74), s, (0, .05, .37), bev=.02, parent=b); [W.box((.13, .10, .14), s, (x, -.22, .80), bev=.01, parent=b) for x in (-.26, 0, .26)]
    for x in (-.42, .42): W.cyl(.19, 1.0, d, (x, -.12, 0), parent=b, n=14); W.cone(.25, .52, M('#7a5ad0'), (x, -.12, 1.0), parent=b, n=14); W.ball(.05, M('#ffd75e'), (x, -.12, 1.54), sub=1, parent=b)
    W.cyl(.21, 1.30, s, (0, .22, 0), parent=b, n=14); W.cone(.28, .56, M('#7a5ad0'), (0, .22, 1.30), parent=b, n=14); eyes(W, b, .98, .12, -.16, .16); m((0, -.27, .32), .17); return 2.25


def cactus(W, b, m):
    M = lambda c: W.mat(c, 'matte'); g = M('#4fb878'); W.lathe([(0, 0), (.30, 0), (.38, .36), (.42, .36), (.42, .46), (0, .46)], M('#d8703a'), parent=b, n=18); W.ball(.33, g, (0, 0, .86), (1, .95, 1.55), sub=4, parent=b)
    for s, z in ((-1, .74), (1, .90)): W.wire([(s * .24, -.02, z), (s * .50, -.02, z + .02), (s * .54, -.02, z + .34)], .10, g, parent=b)
    for k in range(5): a = k * TAU / 5; W.ball(.10, M('#ff8fc0'), (.10 * math.cos(a), .10 * math.sin(a) - .02, 1.40), (1, 1, .6), sub=2, parent=b)
    W.ball(.07, M('#ffe27a'), (0, -.02, 1.46), sub=2, parent=b)
    for k in range(14): a, z = k * 2.4, .55 + .055 * k; W.cone(.018, .09, M('#eaffd8'), (.30 * math.cos(a), .29 * math.sin(a), z), (math.sin(a) * -1.4, math.cos(a) * 1.4, 0), b, 4)
    eyes(W, b, 1.10, .11, -.27, .16); m((0, -.34, .80), .12); return 1.95


def stump(W, b, m):
    """Old: a beard, eyebrows, rings on top."""
    M = lambda c: W.mat(c, 'matte'); k = M('#9a6440'); W.lathe([(0, 0), (.62, 0), (.50, .16), (.44, .50), (.46, .98), (0, .98)], k, parent=b, n=16); W.lathe([(0, .98), (.42, .98), (.40, 1.02), (0, 1.02)], M('#f0cf98'), parent=b, n=20); [W.ring(r, .018, M('#b98a58'), (0, 0, 1.025), parent=b, n=20, k=5) for r in (.12, .23, .33)]
    for a in (.5, 1.9, 3.9, 5.6): W.ball(.15, k, (.55 * math.cos(a), .50 * math.sin(a), .06), (1.4, 1, .6), sub=2, parent=b)
    W.cyl(.07, .40, k, (.42, .04, .70), (0, 1.0, 0), parent=b, n=8); W.ball(.13, M('#6fc05a'), (.80, .04, .95), (1.3, 1, .8), sub=2, parent=b); eyes(W, b, .80, .115, -.42, .18)
    for s in (-1, 1): W.ball(.12, M('#f6f3ff'), (s * .19, -.46, .98), (1.3, .5, .42), (0, s * .3, 0), sub=2, parent=b); W.ball(.15, M('#f6f3ff'), (s * .15, -.52, .56), (1.25, .5, .5), (0, s * .35, 0), sub=2, parent=b)
    for j, (x, z, r) in enumerate(((-.24, .36, .15), (.24, .36, .15), (-.13, .20, .16), (.13, .20, .16), (0, .06, .15))): W.ball(r, M('#f6f3ff'), (x, -.53, z), (1, .6, 1.1), sub=2, parent=b)
    m((0, -.60, .38), .11); return 1.6


def gramophone(W, b, m):
    """Its horn is its mouth."""
    M = lambda c: W.mat(c, 'matte'); W.box((.86, .62, .50), M('#b8683a'), (0, .0, .27), bev=.04, parent=b); W.box((.94, .70, .08), M('#7a3f2a'), (0, 0, .05), bev=.02, parent=b); d = W.cyl(.29, .05, M('#2a2036'), (-.05, .02, .52), parent=b, n=22); W.cyl(.10, .06, M('#ff7a6a'), (-.05, .02, .525), parent=b, n=14); W.wire([(.43, 0, .30), (.56, 0, .30), (.56, 0, .46)], .03, M('#ffd75e'), parent=b)
    W.wire([(.30, .16, .52), (.34, .26, .80), (.12, .24, .98)], .055, M('#c98a2a'), parent=b); g = W.group((.02, .22, .92), (.62, 0, 0), parent=b); W.lathe([(0, -.02), (.07, 0), (.09, .16), (.16, .34), (.32, .50), (.52, .58), (.55, .60), (.52, .62)], M('#ffcf5a'), parent=g, n=26); W.lathe([(.52, .62), (.30, .53), (.14, .36), (0, .30)], M('#d98a2a'), parent=g, n=26)
    for k in range(8): a = k * TAU / 8; W.ball(.07, M('#fff0b0'), (.52 * math.cos(a), .52 * math.sin(a), .60), (1, 1, .5), sub=2, parent=g)
    eyes(W, b, .36, .125, -.33, .20); m((0, 0, .50), .24, g, up=True); return 1.95


def balloon(W, b, m):
    """The highest note: it floats."""
    M = lambda c: W.mat(c, 'matte'); g = W.group((0, 0, .1), parent=b); W.move(g, lambda t: dict(dz=.08 * math.sin(t * 2), dx=.04 * math.sin(t * 1.3)))
    for k in range(10): a = k * TAU / 10; W.ball(.30, M(['#ff6a5a', '#fff2dc'][k % 2]), (.27 * math.cos(a), .27 * math.sin(a), 1.32), (1, 1, 1.75), sub=3, parent=g)
    W.ball(.12, M('#ffd75e'), (0, 0, 1.84), (1, 1, .5), sub=2, parent=g); W.lathe([(0, 0), (.20, 0), (.24, .24), (0, .24)], M('#b07a48'), (0, 0, .12), parent=g, n=12); [W.cyl(.016, .62, M('#f6ecd6'), (x, y, .34), (0, 0, 0), parent=g, n=5) for x, y in ((-.19, -.1), (.19, -.1), (0, .2))]
    eyes(W, g, 1.50, .125, -.50, .20); m((0, -.58, 1.12), .14, g); return 2.45


def bell(W, b, m):
    """Silver: it swings on its word."""
    s = W.mat('#dfe4f6', 'matte', glow=.12); M = lambda c: W.mat(c, 'matte'); [W.box((.09, .12, 1.62), M('#8a5a3a'), (x, .12, .81), bev=.02, parent=b) for x in (-.60, .60)]; W.box((1.36, .14, .13), M('#a8744a'), (0, .12, 1.62), bev=.02, parent=b); g = W.group((0, .06, 1.52), (-.50, 0, 0), parent=b)
    W.lathe([(0, 0), (.13, -.03), (.21, -.16), (.25, -.48), (.33, -.74), (.52, -.96), (.54, -1.03), (.46, -1.03), (.30, -.80), (0, -.70)], s, parent=g, n=28); W.ring(.50, .055, W.mat('#8f9ad0', 'matte'), (0, 0, -.98), parent=g, n=28, k=8); W.ring(.255, .03, W.mat('#8f9ad0', 'matte'), (0, 0, -.44), parent=g, n=24, k=6); W.ball(.15, W.mat('#ffd75e', 'matte'), (0, -.02, -1.08), sub=3, parent=g); eyes(W, g, -.30, .10, -.25, .125); m((0, -.33, -.62), .10, g)
    W.move(g, lambda t: dict(ry=.34 * math.sin((t - m.at) * 9) * m.open(t))); return 2.05


def pumpkin(W, b, m):
    M = lambda c: W.mat(c, 'matte'); [W.ball(.34, M(['#f0852e', '#f89c3e'][k % 2]), (.25 * math.cos(k * TAU / 9), .25 * math.sin(k * TAU / 9), .44), (1, 1, 1.22), sub=3, parent=b) for k in range(9)]; W.wire([(0, 0, .80), (.03, 0, 1.0), (.16, 0, 1.12)], .07, M('#4a8a48'), parent=b); W.wire([(.02, 0, .84), (-.25, -.1, .92), (-.36, -.12, .78)], .03, M('#6fc05a'), parent=b); W.ball(.14, M('#6fc05a'), (-.40, -.12, .84), (1.2, 1, .4), sub=2, parent=b)
    eyes(W, b, .74, .12, -.46, .20); m((0, -.57, .38), .16); return 1.6


def octopus(W, b, m):
    M = lambda c: W.mat(c, 'matte'); c = M('#b070d8'); W.ball(.42, c, (0, .02, .78), (1, .95, 1.1), sub=4, parent=b)
    for k in range(7):
        a = PI + .1 + k * (PI - .2) / 6; g = W.group((.24 * math.cos(a), .20 * math.sin(a), .34), parent=b); q = (math.cos(a), math.sin(a)); W.wire([(0, 0, .05), (.20 * q[0], .22 * q[1], -.20), (.40 * q[0], .40 * q[1], -.26), (.48 * q[0], .50 * q[1], -.08)], .085, c, parent=g); W.move(g, lambda t, k=k: dict(rz=.18 * math.sin(t * 4 + k * 1.3)))
    for k in range(4): W.ball(.05, M('#d9aef0'), (.30 * math.cos(k * 1.4), .05 + .22 * math.sin(k * 1.4), 1.12), sub=1, parent=b)
    W.cyl(.24, .05, M('#2a2036'), (.10, .06, 1.20), (0, .18, 0), parent=b, n=18); W.cyl(.16, .30, M('#2a2036'), (.10, .06, 1.22), (0, .18, 0), parent=b, n=18); W.cyl(.165, .07, M('#ff7a6a'), (.10, .06, 1.25), (0, .18, 0), parent=b, n=18); eyes(W, b, .92, .125, -.37, .20); m((0, -.42, .62), .11); return 1.95


def cat(W, b, m):
    """In its box."""
    M = lambda c: W.mat(c, 'matte'); c, k = M('#f5a04c'), M('#d8a56c'); W.box((.98, .74, .44), k, (0, .02, .22), bev=.02, parent=b); W.box((.88, .64, .04), M('#8a5e38'), (0, .02, .44), bev=.01, parent=b); W.box((.94, .04, .24), M('#e6bb84'), (0, -.42, .38), (.9, 0, 0), bev=.01, parent=b); [W.box((.04, .68, .24), M('#e6bb84'), (s * .56, .02, .40), (0, s * .9, 0), bev=.01, parent=b) for s in (-1, 1)]
    W.ball(.38, c, (0, -.02, .86), (1.1, .92, .95), sub=4, parent=b)
    for s in (-1, 1): W.cone(.15, .28, c, (s * .25, .0, 1.12), (0, s * .30, 0), b, 4); W.cone(.08, .16, M('#ffb8c0'), (s * .25, -.07, 1.14), (.1, s * .30, 0), b, 4); W.ball(.13, M('#fff2dc'), (s * .20, -.42, .52), (1, 1, .8), sub=2, parent=b); W.ball(.12, M('#fff2dc'), (s * .09, -.35, .74), (1, .6, .8), sub=2, parent=b)
    [W.wire([(x, .02 - .1, 1.22), (x * .9, -.24, 1.12)], .022, M('#c86a2a'), parent=b) for x in (-.09, 0, .09)]; W.ball(.045, M('#ff8f9a'), (0, -.42, .82), sub=2, parent=b); t_ = W.group((.38, .22, .44), parent=b); W.wire([(0, 0, 0), (.16, .02, .30), (.10, .0, .60), (.22, 0, .80)], .07, c, parent=t_); W.move(t_, lambda t: dict(ry=.3 * math.sin(t * 3))); eyes(W, b, .98, .115, -.31, .19); m((0, -.42, .70), .09); return 1.75


def cabin(W, b, m):
    """Nobody lives here yet."""
    M = lambda c: W.mat(c, 'matte'); W.box((.84, .72, .72), M('#8f8cb8'), (0, .02, .36), bev=.02, parent=b); W.flat([(-.42, 0), (.42, 0), (0, .50)], .70, M('#8f8cb8'), (0, .02, .72), parent=b, bev=.01)
    for s in (-1, 1): W.box((.74, .92, .08), M('#5a5890'), (s * .27, .0, .98), (0, s * .87, 0), bev=.01, parent=b)
    W.cyl(.09, .42, M('#6c6894'), (.27, .20, 1.0), parent=b, n=8); W.box((.26, .04, .44), M('#2e2a58'), (0, -.36, .24), bev=.01, parent=b); eyes(W, b, .86, .11, -.40, .17, shut=True, col='#2e2a58'); return 1.75


ALL = [mushroom, chick, penguins, teapot, castle, cactus, stump, gramophone, balloon, bell, pumpkin, octopus, cat, cabin]


def ducks(W, xs, f, at, arrive, B):
    """In the river: they hum."""
    M = lambda c: W.mat(c, 'matte')
    for k, x in enumerate(xs):
        s = .30 if k else .36; y = f(x) - .02; g = W.group((x, y, .06)); arrive(W, g, x, y, at + .12 * k, s * 1.3, '#dff8ff'); b = W.group((0, 0, 0), (0, 0, -.35), parent=g); c = M(['#fffdf2', '#ffd84a', '#ffd84a', '#ffb0c8', '#ffd84a'][k % 5]); W.ball(s, c, (0, 0, s * .62), (1.25, .95, .75), sub=3, parent=b); W.cone(s * .4, s * .6, c, (s * 1.0, 0, s * .7), (0, .9, 0), b, 6); W.ball(s * .66, c, (-s * .62, -.02, s * 1.65), sub=3, parent=b); W.ball(s * .32, M('#ff9a3a'), (-s * 1.0, -s * .58, s * 1.50), (1, 1, .5), sub=2, parent=b); eyes(W, b, s * 1.95, s * .20, -s * .52, s * .28, x=-s * .66); [W.ball(s * .5, c, (.10, q * s * .85, s * .72), (1.3, .4, .7), sub=2, parent=b) for q in (-1, 1)]
        W.move(b, lambda t, k=k: (lambda u: dict(dz=.24 * math.sin(math.pi * u) if u < 1 else 0, rz=.10 * math.sin(t * 2 + k)))(min(1, max([0] + [q for q in [t - a - .09 * k for a in B] if q >= 0][-1:]) / .30)))


def dragon(W, x, y, come, at=0):
    """Curled up asleep in the grass, a smoke ring now and then."""
    M = lambda c: W.mat(c, 'matte'); g = W.group((x, y, 0)); come(g); c, l = M('#d8587a'), M('#ffd0a8'); n = 22
    for k in range(n):
        u = k / (n - 1); a = -1.9 + u * 5.2; r = .62 - .04 * u; W.ball(.30 - .22 * u ** 1.4, c, (r * math.cos(a), r * .85 * math.sin(a), .26 - .12 * u), sub=3, parent=g)
        if 1 < k < 18: W.cone(.08, .20, l, (r * math.cos(a), r * .85 * math.sin(a), .48 - .22 * u), parent=g, n=4)
    W.ball(.30, c, (.0, -.62, .34), (1.25, .95, .85), sub=3, parent=g); W.ball(.20, c, (-.30, -.68, .28), (1.1, .9, .75), sub=3, parent=g); [W.cone(.09, .34, W.mat('#fff0c8', 'matte'), (.12 + s * .16, -.46, .52), (-.3, .3 + s * .3, 0), g, 6) for s in (-1, 1)]; [W.ball(.035, M('#7a2a4a'), (-.42 + s * .06, -.80, .38), sub=1, parent=g) for s in (-1, 1)]; eyes(W, g, .50, .10, -.82, .13, x=-.04, shut=True)
    w = W.group((.42, -.05, .42), parent=g); W.flat([(0, 0), (.62, .34), (.50, .02), (.62, -.22), (.30, -.16)], .04, M('#ff9a8a'), (0, 0, .10), (0, -.35, .2), parent=w, bev=.005); W.move(w, lambda t: dict(ry=-.18 * math.sin(t * 1.6))); W.move(g, lambda t: dict(sq=1 + .05 * math.sin(t * 1.6)))
    for k in range(3): p = W.ring(.10, .035, M('#f4f2ff'), (x - .55, y - .70, .4), parent=None, n=14, k=6); W.move(p, lambda t, k=k: (lambda u: dict(dz=1.3 * u, dx=-.2 * u, scale=max(.01, .4 + 1.3 * u) * (1 - u ** 3), hide=t < at + .3))((t * .4 + k / 3) % 1))


def sheep(W, x, y, k, come):
    M = lambda c: W.mat(c, 'matte'); g = W.group((x, y, 0), (0, 0, .3 - .5 * (k % 2))); come(g); [W.ball(.17, M('#fffaf0'), (.17 * math.cos(a * 1.05), .11 * math.sin(a * 1.05), .30 + .05 * (a % 2)), sub=2, parent=g) for a in range(6)]; W.ball(.17, M('#fffaf0'), (0, 0, .42), sub=2, parent=g); W.ball(.13, M('#4a4060'), (-.02, -.22, .36), (1, .8, 1.1), sub=2, parent=g); eyes(W, g, .43, .045, -.30, .06, x=-.02); [W.cyl(.03, .18, M('#4a4060'), (a, c, 0), parent=g, n=5) for a in (-.12, .12) for c in (-.08, .08)]; W.hop(g, .14, 2, k)
