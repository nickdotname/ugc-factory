"""Example pictures of New York what-ifs for @nyc.daily.aesthetic (Dylan, 2026-12-26, of instagram.com/minutemapnyc: "This whole account is good nyc inspo").
Each has a true fact in it, read at its source on 2026-12-26:
swamp:  in 1609 Times Square was a red maple swamp where two creeks met and fed a beaver pond (nationalgeographic.com, "Manhattan", on the Mannahatta Project).
tube:   on 7 October 1897 a live cat was sent through the city's new pneumatic mail tubes, about three quarters of a mile, and was fine (hatchingcatnyc.com).
copper: the statue was copper brown; in 1906 Congress set aside $62,000 to repaint it and people objected (history.com)."""
import math
from kit import TAU
from mathutils import Vector
from land import smooth, tree
from sea import SIGN, FPS, car, mussels
PI = math.pi


def plan(): return dict(dur=6.0, shots=[dict(t0=2 * k, t1=2 * k + 2, make=m, bg=b, seed=5 + k) for k, (m, b) in enumerate(((swamp, ('#5a4a8a', .5)), (tube, ('#a8c8e8', .5)), (copper, ('#a8c8e8', .5))))])


def eyes(W, g, z, r, y, gap):
    for s in (-1, 1): W.ball(r, W.mat('#fffdf4', 'candy'), (s * gap, y, z), parent=g); W.ball(r * .56, W.mat('#17131c', 'candy'), (s * gap * .92, y - r * .60, z + r * .06), sub=3, parent=g); W.ball(r * .16, W.mat('#ffffff', 'plastic', glow=3), (s * gap * .92 - r * .2, y - r * 1.12, z + r * .30), sub=2, parent=g)


def beaver(W, loc, face=0.0, s=1.0, hat=''):
    g = W.group(loc, (0, 0, face), s); f, d, b = W.mat('#8a5630', 'felt'), W.mat('#4a2c1c', 'felt'), W.mat('#c89a68', 'felt'); W.ball(.52, f, (0, .05, .52), (1, .92, 1.1), parent=g, sub=4); W.ball(.40, b, (0, -.20, .46), (.9, .7, 1.05), parent=g, sub=4); W.ball(.42, f, (0, -.12, 1.20), (1.08, .95, .9), parent=g, sub=4)
    for q in (-1, 1): W.ball(.11, f, (q * .33, .0, 1.52), parent=g); W.ball(.06, d, (q * .33, -.07, 1.53), parent=g); W.ball(.17, b, (q * .13, -.47, 1.08), (1, .8, .75), parent=g); W.box((.075, .04, .17), W.mat('#fff8e4', 'candy'), (q * .042, -.58, .92), bev=.012, parent=g); W.ball(.13, f, (q * .42, -.30, .62), (.7, 1.5, .7), (.5, 0, q * -.5), parent=g); W.ball(.15, d, (q * .27, -.38, .07), (1, 1.5, .5), parent=g)
    W.ball(.075, d, (0, -.60, 1.18), (1.3, .8, .8), parent=g); eyes(W, g, 1.33, .11, -.42, .17); W.ball(.40, d, (.42, .62, .14), (.72, 1.35, .16), (0, .1, -.5), parent=g)
    if hat: c = W.mat(hat, 'plastic'); W.lathe([(0, .30), (.24, .27), (.35, .10), (.37, 0), (.60, -.02), (.60, -.05), (0, -.05)], c, (0, -.02, 1.55), parent=g); W.box((.05, .5, .06), c, (0, -.02, 1.83), bev=.02, parent=g)
    return g


def taxi(W, loc, rot, s=1.0):
    g = W.group(loc, rot, s); y, k, gl = W.mat('#f7b718', 'candy'), W.mat('#1b1b20', 'plastic'), W.mat('#26323e', 'candy'); W.box((1.7, 4.0, .62), y, (0, 0, .62), bev=.2, parent=g); W.box((1.46, 2.1, .62), gl, (0, .15, 1.18), bev=.2, parent=g); W.box((1.36, 1.7, .12), y, (0, .15, 1.50), bev=.06, parent=g); W.box((.72, .28, .24), W.mat('#fff6d0', 'plastic', glow=2.2), (0, .1, 1.68), bev=.05, parent=g); W.words('TAXI', .19, k, (0, -.05, 1.68), font=SIGN, parent=g, depth=.01)
    for q in (-1, 1):
        for p in (-1, 1): W.cyl(.36, .26, k, (q * .72, p * 1.25, .36), (0, PI / 2, 0), parent=g, n=24)
        W.ball(.15, W.mat('#fff4c8', 'plastic', glow=5), (q * .58, -2.0, .68), (1, .4, 1), parent=g); W.box((.03, 2.4, .10), k, (q * .86, 0, .70), bev=.01, parent=g)
    W.box((1.7, .1, .14), W.mat('#c9ccd1', 'metal'), (0, -2.02, .40), bev=.03, parent=g); return g


def maple(W, loc, s):
    r = W.r; g = W.group(loc, (0, 0, r.uniform(0, 6)), s); W.wire([(0, 0, -.4), (.06, 0, .9), (-.08, .04, 1.9)], .13, W.mat('#5c4236', 'wood'), parent=g); W.wire([(0, 0, 1.0), (.5, .1, 1.7)], .06, W.mat('#5c4236', 'wood'), parent=g)
    for k in range(9): a = k * 2.4; W.ball(.52, W.mat(['#c43a2a', '#e0602e', '#d84a34', '#f08a3a'][k % 4], 'felt'), (.55 * math.cos(a) * (k > 1), .55 * math.sin(a) * (k > 1), 2.1 + .5 * (k % 3) * .7), (1, 1, .85), sub=3, parent=g)


def swamp(W, S, o):
    """Times Square, as it was, with the signs left on."""
    r = W.r; W.dome([(-1, '#2a2450'), (0, '#f09a6a'), (.10, '#d87a8a'), (.32, '#6a5aa8'), (1, '#2a2a68')], 200, (0, 0, 0), .8); water = W.sheet(70, 70, W.mat('#1f4a52', 'water'), z=0.0) if False else W.box((60, 90, .2), W.mat('#24545c', 'water'), (0, 20, -.1), bev=.01); water.active_material.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .08
    say = [['ACORNS', 'LIVE: DAMS', 'TIMBER!'], ['WET 24/7', 'FROG KING', 'SOLD OUT']]
    for q in (-1, 1):
        for k in range(6):
            x, y, w, h = q * (6.4 - .32 * k), 5 + 6.6 * k, 5.0, 13 + 6 * r.random() + 1.6 * k; W.box((w, 6.0, h), W.mat(['#4a4668', '#5a4a5c', '#3c4a68', '#64505a'][k % 4], 'wall'), (x, y, h / 2 - .4), bev=.05)
            for a in range(7):
                for b in range(int(h / 1.3)): r.random() < .55 and W.box((.05, .42, .62), W.mat(['#ffd98a', '#ffc070', '#8ad0ff'][(a + b) % 3], 'plastic', glow=1.6), (x - q * 2.52, y - 2.5 + .84 * a, .9 + 1.3 * b), bev=.01)
            for b in range(int(h / 1.3)): [r.random() < .5 and W.box((.46, .05, .62), W.mat('#ffd98a', 'plastic', glow=1.3), (x - 1.9 + .95 * a, y - 3.02, .9 + 1.3 * b), bev=.01) for a in range(5)]
            if k < 3: z = [5.4, 7.6, 10.4][k]; g = W.group((x - q * 3.55, y - 1.5, z), (0, 0, -q * .42), [.62, .70, .80][k]); W.box((4.3, .24, 2.5), W.mat('#15151c', 'plastic'), bev=.06, parent=g); W.box((4.0, .1, 2.2), W.mat([['#e0355a', '#1fa8c8', '#f0a020'], ['#7a3ad8', '#1f9a5a', '#e04a28']][q > 0][k], 'plastic', glow=1.5), (0, -.12, 0), bev=.03, parent=g); W.words(say[q > 0][k], .62 if k else .72, W.mat('#fff9e8', 'plastic', glow=4), (0, -.2, 0), font=SIGN, parent=g, depth=.02)
    for x, y, s in ((-3.4, 3.2, 1.0), (3.5, 4.4, 1.15), (-2.7, 8.5, 1.1), (2.6, 10.5, 1.2), (-1.6, 15, 1.2), (1.2, 20, 1.3), (-3.6, 12, 1.1), (-.3, 27, 1.5)): maple(W, (x, y, 0), s)
    for k in range(46): a = -3.0 + 6.0 * k / 45; W.cyl(r.uniform(.07, .15), r.uniform(1.0, 2.0), W.mat(['#8a6038', '#6e4a2c', '#a87a4a'][k % 3], 'wood'), (a, -1.1 + r.uniform(-.35, .35), r.uniform(-.05, .42)), (r.uniform(-.4, .4), PI / 2 + r.uniform(-.35, .35), r.uniform(-.4, .4)), n=9)
    beaver(W, (-.95, -1.3, .55), .18, 1.0, '#f2c230'); beaver(W, (1.25, -1.0, .50), -.35, .82); beaver(W, (2.35, .6, -.25), -.6, .75); t = taxi(W, (.35, 3.3, -.28), (.05, .06, .22), .92); beaver(W, (.30, 3.2, 1.15), .2, .72, '#1f6ab8'); W.move(t, lambda u: dict(dz=.04 * math.sin(u * 2)))
    for k in range(26): x, y = r.uniform(-3.4, 3.4), r.uniform(-2.8, 9); W.lathe([(0, 0), (.24, 0), (.25, .02), (0, .03)], W.mat('#4f9a4a', 'felt'), (x, y, .01), n=14); k % 4 == 0 and W.ball(.10, W.mat('#ffd0e0', 'candy'), (x, y, .09))
    for k in range(34): q = 1 if k % 2 else -1; x, y = q * r.uniform(1.9, 3.7), r.uniform(-3, 5); W.wire([(x, y, 0), (x + .05, y, .7), (x + r.uniform(-.2, .2), y, r.uniform(1.1, 1.7))], .02, W.mat('#6a8a3a', 'felt')); k % 2 and W.ball(.07, W.mat('#6e4628', 'felt'), (x + .02, y, 1.0), (1, 1, 2.6))
    W.sun(16, 170, 2.6, '#ffb080', 3); W.area((-3, -7, 6), (0, 1, 1), 5, 520, '#ffe0c0'); W.area((4, -5, 5), (0, 2, 1), 4, 260, '#90b0ff'); S.exposure = .15
    return lambda t: ((.15, -7.3 + .2 * t, 2.15), (0, 3, 3.0), 62, 0)


def cat(W, g, col='#f0a04c'):
    c, w = W.mat(col, 'felt'), W.mat('#fff4e2', 'felt'); W.ball(.52, c, (0, 0, 0), (1.05, .92, .92), parent=g, sub=4); W.ball(.22, w, (0, -.40, -.16), (1.25, .7, .8), parent=g)
    for q in (-1, 1): W.cone(.19, .40, c, (q * .30, .0, .30), (0, q * .32, 0), g, 4); W.cone(.10, .24, W.mat('#ff9eae', 'felt'), (q * .30, -.09, .33), (.1, q * .32, 0), g, 4); [W.wire([(q * .22, -.52, -.14 + .05 * j), (q * .66, -.52, -.20 + .13 * j)], .009, W.mat('#fffdf4', 'plastic'), parent=g) for j in range(3)]; W.ball(.17, w, (q * .30, -.42, -.52), (1, 1, .85), parent=g)
    for x in (-.12, 0, .12): W.wire([(x, -.22, .44), (x * 1.1, -.40, .32)], .028, W.mat('#c86a28', 'felt'), parent=g)
    W.ball(.055, W.mat('#ff7f90', 'candy'), (0, -.56, -.05), (1.3, .7, .8), parent=g); eyes(W, g, .10, .155, -.40, .20); W.ring(.20, .035, W.mat('#8a5a2a', 'plastic'), (-.20, -.47, .10), (PI / 2, 0, 0), parent=g); W.ring(.20, .035, W.mat('#8a5a2a', 'plastic'), (.20, -.47, .10), (PI / 2, 0, 0), parent=g)


def tube(W, S, o):
    """Under Broadway in 1897: the mail goes by air, and so does a cat."""
    r = W.r; W.dome([(-1, '#7a5a3a'), (0, '#ffe4b8'), (.2, '#a8d4ee'), (1, '#4a8ad0')], 200, (0, 0, 0), .9)
    W.box((40, 3, 9.9), W.mat('#7a4e30', 'bread'), (0, 2.6, -3.55), bev=.05); W.box((40, 3.02, .9), W.mat('#5a3a28', 'bread'), (0, 2.58, .95), bev=.05); W.box((40, 7, .26), W.mat('#4a4a52', 'wall'), (0, 4.4, 1.5), bev=.03); W.box((40, 1.0, .20), W.mat('#b8b0a4', 'wall'), (0, 1.5, 1.66), bev=.04)
    for k in range(70): W.ball(r.uniform(.05, .24), W.mat(['#a88a6a', '#8a7a6a', '#c0a888'][k % 3], 'wall'), (r.uniform(-7, 7), 1.12, r.uniform(-4.3, .9)), (1.2, .5, .9), sub=2)
    for x, c in ((-5.4, '#b0563c'), (-1.7, '#d0a878'), (2.1, '#8a4a3a'), (5.8, '#c08a6a')):
        W.box((3.5, 3, 7), W.mat(c, 'wall'), (x, 9, 4.9), bev=.05); W.box((3.7, 3.2, .3), W.mat('#e8dcc4', 'wall'), (x, 9, 8.4), bev=.05)
        for a in range(3): [W.box((.62, .1, 1.0), W.mat('#33485a', 'candy'), (x - 1.05 + 1.05 * a, 7.48, 2.9 + 1.7 * b), bev=.02) for b in range(3)]
    cb = W.group((2.5, 3.6, 1.62)); W.box((1.0, 1.5, .85), W.mat('#23303e', 'candy'), (0, 0, .95), bev=.12, parent=cb); [W.ring(.42, .05, W.mat('#c89a4a', 'metal'), (q * .62, .45, .45), (0, PI / 2, 0), parent=cb) for q in (-1, 1)]; [W.ring(.32, .05, W.mat('#c89a4a', 'metal'), (q * .58, -.6, .35), (0, PI / 2, 0), parent=cb) for q in (-1, 1)]
    for x in (-3.0, 1.1): W.cyl(.05, 2.0, W.mat('#2a3a34', 'metal'), (x, 1.7, 1.7), n=12); W.ball(.2, W.mat('#ffe8a8', 'plastic', glow=6), (x, 1.7, 3.85))
    p = W.group((0, .0, -1.55), (0, PI / 2, 0)); R = 1.02; br = W.mat('#d8a040', 'metal'); gl = W.lathe([(R, -14), (R, 14)], W.mat('#f4c88a', 'clear'), parent=p, n=48); [W.ring(R + .02, .09, br, (0, 0, z), parent=p, n=48) for z in (-6.2, -3.1, 3.1, 6.2)]; [W.ball(.07, br, ((R + .1) * math.cos(a), (R + .1) * math.sin(a), z), sub=2, parent=p) for z in (-3.1, 3.1) for a in [TAU * j / 12 for j in range(12)]]
    c = W.group((.55, .0, -1.55)); W.move(c, lambda t: dict(dx=.06 * math.sin(t * 20), rx=.05 * math.sin(t * 9))); red = W.mat('#c8382c', 'candy'); W.lathe([(0, -1.5), (.62, -1.5), (.86, -1.34), (.90, -1.2), (.90, -.62), (.84, -.60), (0, -.60)], red, rot=(0, PI / 2, 0), parent=c, n=40); W.ring(.88, .06, br, (-1.15, 0, 0), (0, PI / 2, 0), parent=c); W.ring(.88, .06, br, (-.62, 0, 0), (0, PI / 2, 0), parent=c); W.lathe([(0, .95), (.5, .92), (.84, .72), (.90, .6), (.84, .6), (0, .6)], red, rot=(0, PI / 2, 0), parent=c, n=40); W.ring(.88, .06, br, (.62, 0, 0), (0, PI / 2, 0), parent=c); W.words('U.S. MAIL', .22, W.mat('#fff4d8', 'plastic', glow=.6), (-.90, -.93, 0), font=SIGN, parent=c, depth=.01)
    k = W.group((0, -.10, .02), (0, 0, .12), 1.08, parent=c); cat(W, k)
    for j in range(15): x = -1.6 - .42 * j; l = W.group((x, r.uniform(-.5, .3), -1.55 + r.uniform(-.55, .55)), (r.uniform(-.6, .6), r.uniform(-.8, .8), r.uniform(-.5, .5))); W.box((.46, .025, .30), W.mat(['#fff6e2', '#f6e0c0', '#dfeaf6'][j % 3], 'paper'), bev=.006, parent=l); W.box((.08, .03, .09), W.mat(['#d83a3a', '#3a6ad8', '#3a9a5a'][j % 3], 'paper'), (.15, -.004, .07), bev=.004, parent=l)
    for j in range(16): y, z = r.uniform(-.7, .2), -1.55 + r.uniform(-.8, .8); W.wire([(-1.3 - r.uniform(0, 3), y, z), (-3.2 - r.uniform(0, 3), y, z)], .012, W.mat('#ffffff', 'plastic', glow=1.4), smooth=False)
    W.sun(42, 200, 3.0, '#ffe8c8', 4); W.area((-2, -7, 2), (0, 0, -1.4), 5, 700, '#fff0dc'); W.area((4, -5, -3), (0, 0, -1.4), 3, 240, '#ffd0a0'); S.exposure = .1
    return lambda t: ((.35, -8.6, -.2), (.15, 1, -.05), 54, 0)


def copper(W, S, o):
    """She was the colour of a penny."""
    r = W.r; W.dome([(-1, '#2a6a9a'), (-.02, '#ffd9b0'), (.10, '#ffc49a'), (.35, '#7ab4e0'), (1, '#2f6fc0')], 260, (0, 0, 0), .95); w = W.box((260, 260, .2), W.mat('#2a6a8a', 'water'), (0, 100, -.6), bev=.01); st = W.mat('#d8c8a8', 'wall'); c = W.mat('#d07038', 'metal'); c.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .30; d = W.mat('#a85428', 'metal')
    W.lathe([(0, 0), (6.4, 0), (6.4, .5), (0, .5)], W.mat('#6aa850', 'felt'), (0, 0, -.5), n=40)
    for k in range(11): a = TAU * k / 11; W.box((1.6, 1.6, .8), st, (3.0 * math.cos(a), 3.0 * math.sin(a), .3 + .004 * k), (0, 0, a + PI / 4), bev=.05)
    W.lathe([(0, 0), (3.0, 0), (3.0, .9), (0, .9)], st, n=11); W.box((2.9, 2.9, 1.2), st, (0, 0, 1.4), bev=.06); W.box((2.3, 2.3, 2.0), st, (0, 0, 2.8), bev=.06); W.box((2.6, 2.6, .3), st, (0, 0, 3.9), bev=.05); [W.box((.24, .1, 1.1), W.mat('#8a7a60', 'wall'), (-.72 + .48 * k, -1.17, 2.9), bev=.02) for k in range(4)]
    g = W.group((0, 0, 4.05)); W.lathe([(0, 0), (.98, 0), (.94, .3), (.80, 1.3), (.68, 2.2), (.66, 2.6), (.58, 2.95), (.24, 3.12), (0, 3.12)], c, parent=g, n=30)
    for k in range(20): a = TAU * k / 20; W.wire([(1.0 * math.cos(a), 1.0 * math.sin(a), .02), (.84 * math.cos(a + .06), .84 * math.sin(a + .06), 1.3), (.66 * math.cos(a + .16), .66 * math.sin(a + .16), 2.5)], .085, c if k % 2 else d, parent=g)
    [W.wire([(-.62, -.28, 2.75 - .28 * j), (-.05, -.78, 2.1 - .30 * j), (.60, -.38, 1.65 - .30 * j)], .10, c if j % 2 else d, parent=g) for j in range(4)]; W.ball(.19, c, (0, 0, 3.2), (1, 1, 1.4), parent=g); h = W.group((0, -.02, 3.72), parent=g); W.ball(.48, c, (0, 0, 0), (.94, .92, 1.06), parent=h, sub=4)
    for k in range(13): a = PI * (k / 12) ; W.ball(.17, d, (.47 * math.cos(a), .12 + .30 * math.sin(a) * .6, -.05 + .42 * math.sin(a)), parent=h)
    W.lathe([(.44, 0), (.52, .04), (.54, .24), (.48, .24), (.42, .06)], c, (0, .02, .24), (-.12, 0, 0), parent=h, n=30); [W.cone(.075, .82, c, (.50 * math.sin(a), .02 - .10 * math.cos(a), .42 + .02 * math.cos(a)), (.10, a, 0), h, 8) for a in [(-3 + k) * .42 for k in range(7)]]
    eyes(W, h, .02, .11, -.40, .17); W.wire([(-.12, -.45, -.20), (0, -.48, -.25), (.12, -.45, -.20)], .022, W.mat('#6a2c14', 'matte'), parent=h); W.ball(.05, c, (0, -.47, -.08), parent=h)
    W.wire([(-.52, 0, 2.75), (-.86, -.05, 3.3), (-.90, -.08, 4.1), (-.88, -.08, 4.7)], .17, c, parent=g); W.ball(.24, c, (-.88, -.08, 4.8), parent=g); W.lathe([(.05, 0), (.10, .5), (.30, .62), (.34, .80), (.10, .82), (0, .82)], d, (-.88, -.08, 4.75), parent=g, n=20); [W.lathe([(0, 0), (.22 - .06 * q, .16), (.15, .42), (0, .82 - .16 * q)], W.mat(['#ffb030', '#fff0b0'][q], 'plastic', glow=[3, 6][q]), (-.88, -.08 - .06 * q, 5.55), parent=g, n=14) for q in (0, 1)]
    W.wire([(.52, 0, 2.7), (.88, -.18, 2.2), (.70, -.55, 1.95)], .17, c, parent=g); tb = W.group((.62, -.66, 2.3), (-.15, .16, -.25), parent=g); W.box((.62, .14, .92), d, bev=.03, parent=tb); W.words('1886', .19, W.mat('#ffd9a0', 'metal'), (0, -.08, 0), font=SIGN, parent=tb, depth=.02)
    for k in range(3):                                                                              # the painters of 1906 who never got to start
        x = [-1.5, 1.55, .2][k]; z = [5.0, 5.5, 4.35][k]; q = W.group((x, -1.25 - .25 * (k == 2), z), (0, 0, -.3 * (x > 0) + .3 * (x < 0)), .9); W.box((1.0, .4, .05), W.mat('#c89a5a', 'wood'), (0, 0, 0), bev=.01, parent=q); [W.wire([(s * .45, 0, 0), (s * .45, 0, 14)], .012, W.mat('#efe4c8', 'plastic'), parent=q, smooth=False) for s in (-1, 1) if k < 2]
        W.ball(.17, W.mat(['#f4f4f8', '#e8eef8', '#f4f4f8'][k], 'felt'), (-.12, 0, .24), (1, .9, 1.3), parent=q); W.ball(.15, W.mat(['#e8b088', '#8a5a3c', '#c88a60'][k], 'candy'), (-.12, -.02, .56), parent=q); W.lathe([(0, .10), (.13, .08), (.15, 0), (.22, -.01), (0, -.02)], W.mat('#f4f4f8', 'felt'), (-.12, 0, .64), parent=q, n=18); W.cyl(.12, .20, W.mat('#5ab89a', 'candy'), (.26, -.02, .02), parent=q, n=18); W.lathe([(0, .0), (.115, 0), (.115, .01), (0, .01)], W.mat('#7ad8b8', 'candy'), (.26, -.02, .225), parent=q, n=18); eyes(W, q, .58, .035, -.15, .055)
    for k in range(17): x = -46 + 5.6 * k; h_ = r.uniform(5, 17) * (1.3 if 5 < k < 12 else 1); W.box((4.4, 4, h_), W.mat(['#8a9ab8', '#a0a8c0', '#7a8cb0'][k % 3], 'wall'), (x, 95 + r.uniform(-4, 4), h_ / 2 - .5), bev=.05)
    for x, y in ((-13, 26), (12, 34)): b = W.group((x, y, -.4), (0, 0, .4)); W.box((4.2, 1.5, .8), W.mat('#f07a2a', 'candy'), (0, 0, .4), bev=.15, parent=b); W.box((3.0, 1.2, .8), W.mat('#fff4e0', 'plastic'), (0, 0, 1.1), bev=.08, parent=b)
    W.sun(28, 212, 4.4, '#ffd9a8', 2); W.sun(50, 120, .9, '#a8c8ff', 10); W.area((-4, -9, 6), (0, 0, 6), 5, 500, '#ffe8d0'); S.exposure = .1
    return lambda t: ((-.9, -11.8 + .1 * t, 5.0), (0, 0, 5.65), 54, 0)
