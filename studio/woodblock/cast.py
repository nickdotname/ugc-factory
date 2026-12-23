"""Who and what is on the scroll: cartoon Dylan (curls, brown jacket, woolly collar), her, dogs, waves, pines, hills, houses, rain, birds, words.
Everything is our own drawing. Units: a head is about 200 high; `g` is a Cut (block.py)."""
import math
import numpy as np
from woodblock.block import *

sin, cos, pi = math.sin, math.cos, math.pi


# ---- small things ----
def limb(g, a, b, c, w0, w1, col, w=5., bok=None):
    """two bones as one sleeve"""
    p = sm([a, b, c], False, 8); g.shape(tape(p, np.linspace(w0, w1, len(p))), col, w, bok)
def ik(a, c, l1, l2, side=1):
    dx, dy = c[0] - a[0], c[1] - a[1]; d = max(1e-3, min(math.hypot(dx, dy), (l1 + l2) * .999)); k = cl((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1); th = math.atan2(dy, dx) + side * math.acos(k); return (a[0] + l1 * cos(th), a[1] + l1 * sin(th))
def hand(g, x, y, r=0., k=1., point=False, col='skin'):
    h = g.at(x, y, k, r)
    if point:
        h.shape(sm([(-16, -14), (10, -20), (62, -16), (66, -6), (22, 0), (20, 16), (-8, 20), (-20, 6)]), col, 4)
        for y_ in (4, 12): h.line([(4, y_), (20, y_)], 3)
        return
    h.shape(sm([(-18, -14), (4, -22), (34, -26), (42, -18), (46, -8), (46, 4), (40, 14), (22, 20), (-4, 20), (-20, 10)]), col, 4)
    h.shape(sm([(0, -16), (14, -38), (26, -40), (24, -22), (14, -8)]), col, 4)
    for y_ in (-12, -2, 8): h.line([(20, y_), (44, y_ + 1)], 3)
def cuff(g, x, y, r, k=1.):
    c = g.at(x, y, k, r)
    for i in range(3): c.shape(ell(0, -18 + 18 * i, 14, 12, 14), 'white', 4)
def drops(g, seed, n, x, y, sx, sy, r=9, col='white', w=3.):
    for i in range(n): u, v = hsh(seed, i), hsh(seed, i, 3); g.shape(ell(x + (u - .5) * sx, y + (v - .5) * sy, r * (.4 + hsh(i, 9)), None, 12), col, w)
def heart(x, y, r, a=0.):
    p = np.array([(0, .95), (-.5, .5), (-.95, .02), (-.98, -.45), (-.62, -.82), (-.2, -.72), (0, -.42), (.2, -.72), (.62, -.82), (.98, -.45), (.95, .02), (.5, .5)]) * r; c, s = cos(a), sin(a)
    q = np.vstack([sm(p[:7], False, 6), sm(p[6:], False, 6), p[-1:] * .5 + p[:1] * .5]); return (q @ np.array([[c, s], [-s, c]]) + [x, y]).astype(np.float32)


# ---- people ----
CURLS = [(-86, 26, 30), (-96, -18, 34), (-90, -64, 36), (-64, -104, 38), (-22, -128, 38), (24, -130, 36), (62, -108, 33), (82, -76, 25), (-46, -72, 31), (-6, -92, 31), (34, -90, 27), (-66, -34, 25)]
def hair(g, t, wind=0., col='brown'):
    for i, (x, y, r) in enumerate(CURLS):
        s = 1 + .05 * sin(t * 7 + i * 1.9); x += wind * (y - 40) * .12 + 3 * sin(t * 5 + i); a = i * 1.3 + .25 * sin(t * 6 + i)
        g.shape(ell(x, y, r * s, r * s * .94, 22, a), col, 6, gr=.5); g.line(spiral(x, y, r * .74, 1.7, a, 1 if i % 2 else -1, 26), 5.5, .5, .2)
def eye(g, x, y, k, look, lid, blink=0., side=1):
    e = g.at(x, y, k)
    if blink > .5: e.line(sm([(-19, 2), (0, 8), (19, 1)], False), 7); return
    o = 13 * (1 - lid); p = sm([(-19, 2), (-9, -o), (8, -o - 1), (19, 0), (8, 9), (-8, 10)], True, 6); e.fill(p, 'white', white=False, gr=0)
    e.ink(ell(look[0] * 8, -1 + look[1] * 6, 8.2, 9.2, 18)); e.fill(ell(look[0] * 8 + 3, -5 + look[1] * 6, 2.6, None, 10), 'white', gr=0)
    e.line(sm([(-22, 4), (-10, -o - 1), (8, -o - 2), (22, 1)], False), 8, .4, .5); e.line(sm([(-10, 12), (6, 12), (15, 7)], False), 3)
def mouth(g, x, y, o, w=26, smile=.5):
    m = g.at(x, y)
    if o < .08: m.line(sm([(-w, -6 * smile), (0, 6 * smile), (w, -8 * smile)], False), 6, .3, .3); return
    h = 40 * o; p = sm([(-w, -4 * smile), (-w * .3, -5), (w * .4, -5), (w, -6 * smile), (w * .72, h * .7), (0, h), (-w * .72, h * .65)], True, 6); m.fill(p, 'dark', gr=0)
    m.fill(sm([(-w * .5, h * .66), (0, h * .42), (w * .55, h * .62), (w * .3, h * .86), (0, h * .94), (-w * .35, h * .84)], True, 5), 'red', white=False)
    m.fill([(-w * .72, -3), (w * .72, -4), (w * .56, 5 + h * .06), (-w * .52, 5 + h * .06)], 'white', white=False, gr=0); m.edge(p, 6)
def head(g, t, talk=0., look=(.4, 0), brow=0., lid=.1, blink=0., wind=0., hairc='brown', smile=.6, cheek=1.):
    j = talk * 16
    for x, y, r in ((-74, 62, 26), (-88, 34, 28)): g.shape(ell(x, y, r, None, 20), hairc, 6, gr=.5)
    f = sm([(-60, -74), (4, -94), (62, -70), (76, -24), (74, 18), (67, 54 + j * .5), (42, 88 + j), (6, 96 + j), (-34, 78 + j * .7), (-62, 42), (-72, -10)]); g.shape(f, 'skin', 6, bok=('blush', (0, 40), (-30, 170)), gr=.16)
    if cheek: g.fill(ell(-22, 44, 21, 14, 18, .1), 'pink', white=False, op=.55 * cheek)
    g.shape(sm([(-60, -6), (-78, -16), (-88, 4), (-80, 30), (-62, 28)]), 'skin', 5); g.line(sm([(-66, 2), (-78, 4), (-72, 18)], False), 3.5)
    eye(g, 2, -10, 1.05, look, lid, blink); eye(g, 54, -12, .92, look, lid, blink)
    b = brow * 10
    for x, k, q in ((0, 1, 1), (55, .8, -1)): g.ink(sm([(x - 25 * k, -36 - b + q * brow * 4), (x - 4, -49 - b), (x + 23 * k, -40 - b - q * brow * 3), (x - 2, -40 - b)], True, 6))
    g.line(sm([(33, -14), (40, 8), (55, 26), (50, 36), (34, 34)], False), 5.5, .2, .4)
    mouth(g, 28, 54, talk, 24 + 6 * talk, smile); hair(g, t, wind, hairc)
def wool(g, a, b, n, r, t=0., sag=20):
    for i in range(n):
        u = i / (n - 1); x, y = mix(a[0], b[0], u), mix(a[1], b[1], u) + sag * sin(pi * u); q = r * (.9 + .25 * hsh(i, 5)); g.shape(ell(x, y, q, q * .92, 18), 'white', 5, gr=.08); g.line(spiral(x, y, q * .6, 1.2, i * 2.1 + .2 * sin(t * 6 + i), 1, 16), 3.5)
def bust(g, t):
    """shoulders and collar under a head at 0, 0"""
    p = sm([(-60, 128), (-150, 158), (-214, 226), (-238, 330), (-250, 560), (250, 560), (232, 330), (200, 220), (134, 154), (60, 128)], True, 6); g.shape(p, 'brown', 7, bok=('dark', (0, 260), (0, 540)), gr=.45)
    for s in (-1, 1): g.line(sm([(s * 150, 250), (s * 158, 330), (s * 150, 470), (s * 156, 560)], False), 6); g.line(sm([(s * 90, 300), (s * 104, 380), (s * 92, 460)], False), 4)
    g.line([(0, 200), (-4, 560)], 5); [g.shape(ell(20, 290 + 90 * i, 9, None, 14), 'gold', 4) for i in range(3)]
    g.shape(sm([(-44, 30), (46, 30), (52, 130), (70, 190), (-66, 190), (-50, 130)], True, 5), 'skin', 6, bok=('blush', (0, 170), (0, 90)), gr=.14); wool(g, (-104, 150), (108, 146), 7, 36, t, 44)
def walker(g, t, ph, talk=.3, look=(.5, 0), arms='swing', leg=1., lean=.06, hk=.62, brow=0., feet=None, wind=.3, stalk=0.):
    """all of him, walking right; the ground is y = 0. leg: how long his legs are"""
    L = 150 * leg; hip = -L * 1.9 - 8 * abs(sin(ph)); b = g.at(0, hip, 1, lean); fs = []
    for i, q in enumerate((ph + pi, ph)):
        fx, fy = 62 * leg ** .4 * sin(q), -36 * leg ** .3 * max(0, cos(q)); fs.append((fx, fy)); a = (-6 + 14 * i, hip + 6); c = (fx, fy - 16); k = ik(a, c, L, L, -1)
        if stalk > 0:      # bamboo
            p = np.array([a, k, c], np.float32); col = 'green'; q_ = along(p, 9); g.shape(tape(q_, np.full(9, 15.)), col, 5, bok=('straw', q_[0] - [16, 0], q_[0] + [22, 0]))
            for z in q_[1:-1]: g.shape(ell(z[0], z[1], 19, 6, 14), 'moss', 4)
        else: limb(g, a, k, c, 30, 21, 'indigo' if i else 'night', 5)
        s = g.at(c[0], c[1], 1, -.5 * max(0, cos(q)) * (1 if sin(q) < 0 else -.4)); s.shape(sm([(-20, -14), (14, -14), (26, 0), (50, 8), (52, 18), (-22, 18), (-26, 2)], True, 5), 'dark', 5)
    sh = (4, -150); sw = sin(ph)
    def arm(side, tgt, col='brown'):
        a = (sh[0] + side * 34, sh[1] + 18); k = ik(a, tgt, 74, 74, 1 if side < 0 else 1); r = math.atan2(tgt[1] - k[1], tgt[0] - k[0]); limb(b, a, k, tgt, 27, 20, col, 5); cuff(b, tgt[0], tgt[1], r, .8); hand(b, tgt[0] + 22 * cos(r), tgt[1] + 22 * sin(r), r, .8)
    if arms == 'swing': arm(1, (62 + 50 * -sw, -38 - 16 * abs(sw)))
    elif isinstance(arms, tuple): arm(1, arms[1]) if arms[1] else None
    b.shape(sm([(-36, -168), (40, -168), (60, -110), (58, -30), (62, 24), (-60, 26), (-54, -40), (-58, -110)], True, 6), 'brown', 6, bok=('dark', (0, -60), (0, 40)), gr=.4); b.line([(14, -140), (18, 20)], 4); b.line(sm([(-30, -40), (-34, 0), (-30, 24)], False), 4)
    if arms == 'swing': arm(-1, (-24 + 56 * sw, -34 - 14 * abs(sw)))
    elif arms[0]: arm(-1, arms[0])
    wool(b, (-44, -164), (48, -164), 5, 23, t, 16); head(b.at(8, -238 + 3 * sin(ph * 2), hk, -lean * .6), t, talk, look, brow, wind=wind); return fs, hip
def her(g, t, talk=0., look=(-.3, 0), wind=1., brow=.4):
    """a friend with long dark hair and a red coat; head at 0, 0, facing right (flip for left)"""
    for i in range(7):
        a = i / 6; w = wind * (40 + 22 * sin(t * 5 + i * .8)); p = sm([(-40, -60 + 26 * i), (-96 - 60 * wind, -50 + 34 * i + 16 * sin(t * 4 + i)), (-170 - w * 1.6, -10 + 36 * i + 26 * sin(t * 4 + i * .7)), (-250 - w * 2.2, 24 + 36 * i + 34 * sin(t * 4 - 1 + i * .7))], False, 8); g.shape(tape(p, np.linspace(30, 2, len(p))), 'night', 5, gr=.5)
    g.shape(sm([(-52, 130), (-130, 170), (-168, 260), (-210, 560), (190, 560), (150, 260), (120, 168), (52, 130)], True, 6), 'red', 7, bok=('plum', (0, 280), (0, 600)), gr=.4)
    for s in (-1, 1): g.line(sm([(s * 88, 250), (s * 100, 380), (s * 130, 560)], False), 5)
    g.shape(sm([(-34, 80), (34, 80), (40, 150), (-40, 150)], True, 4), 'skin', 5); g.shape(sm([(-64, 122), (0, 160), (66, 120), (78, 150), (0, 200), (-80, 152)], True, 5), 'straw', 5)
    g.shape(sm([(-58, -70), (4, -92), (60, -68), (72, -22), (70, 16), (60, 56), (34, 92 + talk * 10), (6, 100 + talk * 10), (-32, 78), (-58, 40), (-68, -10)]), 'skin', 6, gr=.14); g.fill(ell(-18, 42, 20, 13, 18), 'pink', white=False, op=.7)
    eye(g, 2, -8, 1.05, look, .05); eye(g, 52, -10, .92, look, .05)
    for x in (0, 54): g.line(sm([(x - 22, -34 - brow * 8), (x, -44 - brow * 8), (x + 20, -36 - brow * 8)], False), 6)
    g.line(sm([(34, -10), (42, 12), (52, 24), (38, 30)], False), 4.5)
    if talk > .1: mouth(g, 28, 54, talk, 18)
    else: g.fill(sm([(8, 56), (22, 50), (28, 53), (36, 49), (48, 54), (30, 65)], True, 5), 'red', white=False); g.line(sm([(8, 56), (28, 58), (49, 53)], False), 3.5)
    g.shape(sm([(-74, 60), (-92, -20), (-80, -92), (-20, -132), (44, -122), (80, -78), (82, -30), (62, -62), (20, -84), (-24, -66), (-50, -30), (-54, 40)], True, 7), 'night', 6, gr=.5)
    for i in range(5): g.line(sm([(-10 + 14 * i, -120 + i * 4), (-40 + 12 * i, -104 + 5 * i), (-66 + 10 * i, -50 + 2 * i)], False), 3, op=.9)


# ---- dogs ----
DOGS = dict(sausage=dict(L=190, h=40, leg=34, col='brown', bel='gold', ear='flop', snout=54), spot=dict(L=120, h=44, leg=84, col='white', bel='white', ear='flop', snout=44, spots=1), fox=dict(L=112, h=48, leg=62, col='gold', bel='white', ear='up', snout=36, curl=1),
            poodle=dict(L=104, h=40, leg=80, col='rose', bel='rose', ear='flop', snout=46, wool=1), hound=dict(L=140, h=40, leg=112, col='grey', bel='pale', ear='flop', snout=62), pug=dict(L=88, h=48, leg=36, col='straw', bel='straw', ear='flop', snout=16, mask=1), wolf=dict(L=132, h=56, leg=80, col='indigo', bel='pale', ear='up', snout=48))
def dog(g, kind, ph, t, look=(.5, 0), talk=0., brow=0.):
    """side on, trotting right, ground at 0"""
    d = DOGS[kind]; L, h, G, col = d['L'], d['h'], d['leg'], d['col']; y = -G - h * .7 - 5 * abs(sin(ph * 2)); tl = .5 * sin(t * 16)
    tp = sm([(-L * .48, y - 10), (-L * .62, y - 48), (-L * .56 - 40 * tl, y - 92)] if not d.get('curl') else [(-L * .46, y - 14), (-L * .72, y - 58), (-L * .5, y - 92), (-L * .34, y - 66 + 8 * tl), (-L * .5, y - 56)], False, 8); g.shape(tape(tp, np.linspace(13, 6 if not d.get('curl') else 14, len(tp))), col, 5)
    if d.get('wool'): g.shape(ell(-L * .56 - 40 * tl, y - 96, 22, None, 16), 'white', 5)
    for i, (x, q) in enumerate(((-L * .34, pi * .5), (L * .36, pi * 1.4), (-L * .42, pi * 1.5), (L * .28, .4))):
        fx, fy = x + G * .42 * sin(ph + q), -G * .24 * max(0, cos(ph + q)); limb(g, (x, y + h * .3), ik((x, y + h * .3), (fx, fy - 6), G * .62 + 8, G * .62 + 8, 1 if x < 0 else -1), (fx, fy - 6), h * .34, 9, col, 5)
        if d.get('wool'): g.shape(ell(fx, fy - 18, 16, None, 14), 'white', 4)
        g.shape(ell(fx + 7, fy - 5, 15, 8, 14), d['bel'], 4)
    limb(g, (L * .4, y), (L * .5, y - h * .6), (L * .58, y - h * 1.2), h * .6, h * .46, col, 5)
    body = sm([(-L * .5, y - h * .3), (-L * .3, y - h * .62), (L * .1, y - h * .5), (L * .46, y - h * .8), (L * .6, y - h * .2), (L * .5, y + h * .55), (L * .1, y + h * .5), (-L * .3, y + h * .46), (-L * .54, y + h * .3)], True, 6); g.shape(body, col, 6, bok=(d['bel'], (0, y), (0, y + h * .8)), gr=.4)
    if d.get('spots'): [g.fill(ell(x * L, y + z * h, r, r * .8, 14, x), 'dark', white=False) for x, z, r in ((-.3, -.2, 15), (0, .06, 11), (.24, -.3, 13), (-.12, .3, 8))]
    if d.get('wool'): [g.shape(ell(L * (.2 + .13 * (i % 4)), y - h * .5 + h * .44 * (i // 4), 22, None, 16), 'white', 5) for i in range(8)]
    n = g.at(L * .6, y - h * 1.35, 1, -.08 + .07 * sin(t * 8)); s = d['snout']; j = 18 * talk
    g.shape(ell(L * .55, y - h * .78, h * .56, 8, 18, .2), 'red', 5)
    if talk > .1: n.shape(sm([(4, 10), (s * .7, 14 + j), (s + 14, 12 + j), (s + 8, 24 + j), (s * .5, 32 + j * .8), (0, 28)], True, 5), 'red', 5)
    n.shape(sm([(-34, 12), (-32, -26), (-4, -42), (26, -30), (s * .7 + 16, -12), (s + 26, -8), (s + 28, 8), (s + 10, 18), (20, 24), (-10, 30)], True, 6), col, 6, gr=.35)
    if d.get('mask'): n.fill(sm([(16, -10), (s + 24, -8), (s + 26, 10), (14, 20)], True, 5), 'dark', white=False)
    n.ink(ell(s + 24, -6, 9, 7, 14)); eye(n, 8, -14, .72, look, .05)
    if d.get('wool'): [n.shape(ell(-20 + 17 * i, -42 - 8 * (i % 2), 19, None, 14), 'white', 5) for i in range(3)]
    if d['ear'] == 'up': n.shape(sm([(-28, -24), (-24, -70 - 6 * sin(t * 9)), (-2, -38)], True, 5), col, 5)
    else: f = 10 * sin(ph * 2); n.shape(sm([(-22, -30), (-40, -10), (-46 - f, 30), (-28 - f, 42), (-14, 14), (-10, -22)], True, 6), 'dark' if col != 'dark' else 'brown', 5)
def pup(g, t, opn=1., tongue=0., tilt=0., col='white', patch='brown', ears=0., look=(0, 0), smile=1., snow=0.):
    """the big puppy's face, front on, about 420 wide; opn: eyes"""
    n = g.at(0, 0, 1, tilt); e = 14 * sin(t * 5) + ears * 60
    n.shape(sm([(-120, -150), (-60, -196), (40, -200), (124, -150), (176, -40), (186, 60), (150, 150), (70, 196), (-70, 196), (-150, 150), (-186, 60), (-176, -40)]), col, 8, gr=.2)
    n.fill(sm([(30, -190), (112, -150), (160, -50), (150, 40), (90, 44), (34, -10), (20, -90)]), patch, white=False, gr=.5)
    for s in (-1, 1):
        n.shape(sm([(s * 96, -172), (s * 176, -168 - e * .5), (s * 250, -80 - e), (s * 262, 60 - e), (s * 214, 110 - e), (s * 176, 40), (s * 150, -60)]), patch, 8, bok=('dark', (s * 170, 0), (s * 240, 110)), gr=.5); n.line(sm([(s * 176, -120), (s * 214, -40 - e * .6), (s * 212, 50 - e)], False), 5)
        x = s * 74
        if opn < .3: n.line(sm([(x - 30, -20), (x, -2), (x + 30, -20)], False), 11, .4, .4)
        else: n.ink(ell(x + look[0] * 8, -26 + look[1] * 8, 28, 34 * opn, 26)); n.fill(ell(x + 10 + look[0] * 10, -40 * opn + look[1] * 8, 9, 10 * opn, 14), 'white', gr=0); n.fill(ell(x - 9 + look[0] * 10, -14 + look[1] * 8, 4.5, None, 10), 'white', gr=0); n.line(sm([(x - s * 14, -84), (x + s * 8, -88), (x + s * 30, -74)], False), 6)
        n.fill(ell(s * 122, 60, 30, 20, 20), 'pink', white=False, op=.7)
    if tongue > 0: q = 60 + 190 * tongue; n.shape(sm([(-46, 96), (46, 96), (56, 96 + q * .6), (34, 96 + q), (-30, 98 + q), (-54, 96 + q * .55)]), 'red', 7, bok=('pink', (0, 110), (0, 96 + q))); n.line([(0, 110), (2, 80 + q)], 5)
    n.shape(sm([(-84, 50), (-40, 18), (40, 18), (84, 50), (80, 96), (36, 116), (0, 98), (-36, 116), (-80, 96)]), 'white', 6, gr=.08); n.ink(sm([(-34, 22), (0, 12), (34, 22), (22, 48), (0, 58), (-22, 48)])); n.fill(ell(-10, 24, 9, 4.5, 12, -.2), 'white', gr=0); n.line([(0, 58), (0, 98)], 6)
    for s in (-1, 1): [n.ink(ell(s * (40 + 14 * i), 74 + 8 * (i % 2), 3.4, None, 8)) for i in range(3)]


# ---- the land ----
def pine(g, x, y, k, t, lean=.15, seed=0):
    p = g.at(x, y, k); w = 8 * sin(t * 1.6 + seed); tr = sm([(0, 20), (30 * lean * 6, -120), (-20 * lean * 6 + w * .4, -260), (60 * lean * 6 + w, -400)], False, 8); p.shape(tape(tr, np.linspace(30, 8, len(tr))), 'dark', 6, bok=('brown', (-30, 0), (40, 0)), gr=.7)
    for i, (u, s, r) in enumerate(((10, -1, 120), (15, 1, 130), (20, -1, 110), (23, 1, 100), (24, -.2, 96))):
        a = tr[min(u, len(tr) - 1)]; c = a + np.array([s * r * .8, -20 + w * .5]); p.line(sm([a, (a + c) / 2 + [0, 14], c], False), 10, 1, .4); cloud = sm([c + [-r * .8, 14], c + [-r * .6, -22], c + [-r * .1, -44], c + [r * .5, -28], c + [r * .8, 10], c + [r * .3, 22], c + [-r * .3, 20]], True, 6); p.shape(cloud, 'moss', 5, bok=('green', c + [0, -10], c + [0, -44]), gr=.45)
        for j in range(7): z = c + [(j - 3) * r * .2, 12]; [p.line([z, z + [d * 9, -20 - 5 * hsh(j, i)]], 3) for d in (-1, 0, 1)]
def hill(g, pts, col, to, x0, x1, base=900, w=6., gr=.4, tufts=0, seed=1):
    top = sm(pts, False, 10); y0 = float(top[:, 1].min()); p = np.vstack([top, [(x1, base), (x0, base)]]); g.fill(p, col, bok=(to, (0, y0), (0, y0 + (base - y0) * .75)), gr=gr); g.line(top, w, 1, 1)
    for i in range(tufts):
        u = top[int(hsh(i, seed) * (len(top) - 1))]; v = u + [0, 20 + 150 * hsh(i, seed, 2)]; g.line(sm([v + [-16, 6], v + [0, -8], v + [16, 6]], False), 4)
def mist(g, y, x0, x1, h, t, seed=0, col='paper', op=1.):
    """a band of bare paper with round ends: the scroll's own cut"""
    n = 7; top = [(mix(x0, x1, i / n) + 60 * sin(seed + i * 2.1), y - h * (.5 + .22 * ((i + seed) % 2)) + 8 * sin(t + i)) for i in range(n + 1)]; bot = [(x + 40, y + h * (.5 + .2 * ((i + seed) % 3 == 0)) + 6 * sin(t + i * 2)) for i, (x, _y) in enumerate(top)][::-1]
    g.fill(sm(top + bot, True, 8), col, op=op, gr=.1)
def house(g, x, y, k, lit=1., seed=0):
    h = g.at(x, y, k); h.shape([(-90, 0), (90, 0), (90, -90), (-90, -90)], 'straw', 5); 
    for i in range(3): c = 'gold' if hsh(i, seed) < lit else 'indigo'; h.shape([(-72 + 52 * i, -20), (-34 + 52 * i, -20), (-34 + 52 * i, -72), (-72 + 52 * i, -72)], c, 4); h.line([(-53 + 52 * i, -20), (-53 + 52 * i, -72)], 3, 1, 1)
    h.shape(sm([(-130, -78), (-70, -120), (-46, -168), (46, -168), (70, -120), (130, -78), (60, -88), (-60, -88)], True, 5), 'indigo', 6, bok=('night', (0, -100), (0, -170))); [h.line([(-40 + 16 * i, -160), (-100 + 33 * i, -92)], 3) for i in range(7)]
def heron(g, ph, t, col='white'):
    """standing or stepping, about 330 high, ground at 0"""
    for q in (0, pi): x, y = 30 * sin(ph + q), -24 * max(0, cos(ph + q)); g.line([(0, -150), ik((0, -150), (x, y), 78, 78, 1), (x, y), (x + 24, y + 3)], 6, 1, .6)
    g.shape(sm([(-96, -140), (-40, -190), (20, -196), (44, -168), (10, -136), (-40, -130)]), col, 5, bok=('sky', (0, -160), (-100, -140)), gr=.1); [g.line(sm([(-10 - 16 * i, -180 + 8 * i), (-50 - 14 * i, -160 + 6 * i), (-84 - 8 * i, -142 + 2 * i)], False), 3.5) for i in range(3)]
    b = 8 * sin(ph * 2); n = sm([(30, -176), (58, -214), (26, -262), (40 + b, -306)], False, 8); g.shape(tape(n, np.linspace(17, 9, len(n))), col, 5, gr=.05); h = g.at(44 + b, -312); h.shape(sm([(-16, 2), (0, -14), (20, -6), (18, 8), (0, 12)]), col, 5, gr=.05); h.shape([(16, -7), (74, 6), (16, 7)], 'gold', 4); h.ink(ell(6, -3, 3.4, None, 8)); h.line(sm([(-8, -8), (-34, -14), (-56, -4)], False), 6)
def bird(g, x, y, k, ph, col='white'):
    """a gull side on, wings beating"""
    b = g.at(x, y, k, .08 * sin(ph)); f = sin(ph); w = lambda dx, s: sm([(-6 + dx, -6), (-20 + dx, -34 * f - 14), (-58 + dx, -78 * f * s - 12), (-104 + dx, -92 * f * s + 14 * (1 - f)), (-62 + dx, -52 * f * s + 6), (24 + dx, -4)], True, 6)
    b.shape(w(20, .8), 'grey', 4, gr=.1); b.shape(sm([(-74, 6), (-88, -6), (-40, -6), (0, -14), (34, -16), (52, -8), (46, 4), (10, 14), (-34, 12)], True, 6), col, 4, gr=.1); b.shape([(49, -10), (72, -2), (48, 3)], 'gold', 3); b.ink(ell(40, -7, 3.2, None, 8))
    q = w(0, 1); b.shape(q, col, 4, gr=.1); b.line(sm([(6, -8), (-34, -44 * f - 6), (-72, -74 * f)], False), 3); b.ink(sm([(-104, -92 * f + 14 * (1 - f)), (-78, -80 * f + 2), (-74, -64 * f + 8)], True, 4))
def rain(sh, t, n=70, seed=1, ang=.16, k=1., op=1.):
    g = sh.cut(); 
    for i in range(n):
        u, v, w = hsh(i, seed), hsh(i, seed, 2), hsh(i, seed, 5); L = (120 + 240 * w) * k; y = ((v + t * (1.5 + w)) % 1.3) * (H + 700) - 500; x = u * (W + 500) - 100 - y * ang; g.line([(x, y), (x - L * ang, y + L)], (2.2 + 2.6 * w) * k, .5, .3, op)
def moon(g, x, y, r, col='straw'): g.shape(ell(x, y, r, None, 60), col, 6, bok=('white', (x, y + r), (x, y - r)), gr=.3)


# ---- water ----
def swell(g, x0, x1, y, amp, lam, ph, col='indigo', to='night', depth=700, lines=5, foam=0., w=6., step=26, sharp=.35):
    """a rolling sea: a crest that leans, its own contour lines below it"""
    x = np.arange(x0, x1 + step, step, dtype=np.float32); q = x / lam * TAU + ph; f = lambda d: np.stack([x + amp * sharp * np.cos(q + d * .3), y + d * 1.0 * amp - amp * (.5 + .5 * np.sin(q + d * .35)) ** 1.6 * math.exp(-d * .5) * 1.1], 1)
    top = f(0); g.fill(np.vstack([top, [(x1, y + depth), (x0, y + depth)]]), col, bok=(to, (0, y - amp), (0, y + depth * .8)), gr=.45)
    for i in range(1, lines): p = f(i * .42); g.fill(tape(p, 5.5 * (1 - i / lines) * (1 + np.sin(q * 2 + i)) + 1.2), 'sky' if i % 2 else 'pale', white=False, op=.9)
    g.line(top, w, 1, 1)
    if foam:
        for j in range(0, len(x), 2):
            h = (.5 + .5 * sin(q[j])) ** 1.6
            if h > .35: r = foam * h * (.7 + .5 * hsh(j, 3)); g.shape(ell(top[j, 0], top[j, 1] + r * .3, r, None, 16), 'white', 4.5, gr=.05); g.line(spiral(top[j, 0], top[j, 1] + r * .3, r * .6, 1.2, j + g.sh.step * .2, 1, 14), 3)
def stream(g, path, w, t, flow=1.2, col='indigo', to='blue', stripes=('sky', 'white', 'sky'), foam=26, nf=26, headk=1., wk=6.):
    """water running along a path: long stripes, foam on both banks travelling with it, a curled head"""
    p = along(path, 70); n = normals(p); u = np.linspace(0, 1, 70); w = np.interp(u, np.linspace(0, 1, len(w)), w).astype(np.float32); wob = np.sin(u * 16 - t * flow * 8) * w * .07; p = p + n * wob[:, None]
    g.fill(_quads(p, n * w[:, None]), col, gr=.45)
    for i, c in enumerate(stripes):
        o = (i + 1) / (len(stripes) + 1) * 2 - 1; g.fill(_quads(p + n * (w * (o + .08 * np.sin(u * 12 - t * flow * 7 + i * 2)))[:, None], n * (w * .075 * (1.2 + np.sin(u * 15 + i * 2.6 - t * flow * 9)))[:, None]), c, white=False)
    for o in (-1, 1): g.line(p + n * (w * o)[:, None], wk, 1, 1)
    for o in (-.45, .05, .5): g.line((p + n * (w * o)[:, None])[4:-6], wk * .6)
    for i in range(nf):
        s = ((i + .5) / nf + t * flow * .12) % 1; o = 1 if i % 2 else -1; j = min(69, int(s * 69)); r = foam * (.45 + .75 * s) * (.75 + .5 * hsh(i, 4)); c = p[j] + n[j] * w[j] * o * 1.02; g.shape(ell(c[0], c[1], r, None, 16), 'white', wk * .8, gr=.05); g.line(spiral(c[0], c[1], r * .62, 1.3, i + t * 4 * o, o, 14), wk * .55)
    if headk:
        e = p[-1]; R = w[-1] * headk
        for i in range(9): a = i / 9 * TAU + t * 1.5; r = R * (.42 + .16 * hsh(i, 8)); c = e + np.array([cos(a), sin(a)]) * R * .8; g.shape(ell(c[0], c[1], r, None, 20), 'white', wk, gr=.05); g.line(spiral(c[0], c[1], r * .66, 1.5, a, 1, 18), wk * .7)
        g.shape(ell(e[0], e[1], R * .8, None, 26), 'white', wk, gr=.05); g.line(spiral(e[0], e[1], R * .6, 2.2, t * 3, 1, 34), wk)
    return p, n, w
def _quads(p, d):
    o = []
    for i in range(0, len(p) - 1, 6): a, b = p[i:i + 8], d[i:i + 8]; o.append(np.vstack([a + b, (a - b)[::-1]]))
    s = [q if _ar(q) > 0 else q[::-1] for q in o]; return [np.asarray(q, np.float32) for q in s]
def _ar(p): return float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


# ---- words ----
def word(g, txt, size, t, t0, col='red', x=0., y=0., gap=.0, hop=0., drop='night', each=.035, r=0., bok=None, w=7., amp=1.):
    """a word stamped down on its beat: each letter lands big and settles, its shadow block under it"""
    if t < t0 - .04: return
    b = g.at(x, y, 1, r)
    for i, (c, q, cx) in enumerate(letters(txt, size, gap)):
        a = t - t0 - i * each
        if a < -.04: continue
        k = 1 + .55 * amp * (1 - out(a, -.04, .11)) - .07 * amp * sin(pi * cl((a - .1) / .16)); d = b.at(cx, -hop * abs(sin(t * 6.4 + i * .9)), k, (hsh(i, len(txt)) - .5) * .09 + .02 * sin(t * 7 + i))
        z = size * .055
        if drop: d.fill([p + [z, z] for p in q], drop, gr=.5); [d.edge(p + [z, z], w * .7) for p in q]
        d.fill(q, col, bok=bok and (bok[0], (0, -size * .75), (0, 0)), gr=.42); [d.edge(p, w) for p in q]
